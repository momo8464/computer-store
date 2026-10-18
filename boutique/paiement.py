"""Paiement Mobile Money (Orange Money, MTN MoMo, Wave) via CinetPay.

Sans clés CinetPay configurées, le site utilise un mode « simulation » :
une fausse page de paiement locale permet de tester tout le parcours.

Règle de sécurité : on ne croit jamais ce que renvoie le navigateur du client.
Le statut d'un paiement est toujours revérifié auprès de CinetPay
(endpoint /payment/check) avant de marquer une commande comme payée.
"""

import json
import logging
import secrets
import urllib.error
import urllib.request

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.db.models.functions import Greatest
from django.urls import reverse
from django.utils import timezone

from .models import Commande, Produit
from .notifications import notifier_nouvelle_commande

logger = logging.getLogger(__name__)

# Canaux affichés sur la page CinetPay selon l'opérateur choisi sur le site.
# Wave reste sur "ALL" : à ajuster selon les canaux activés sur votre compte CinetPay.
CANAUX_CINETPAY = {
    Commande.MODE_ORANGE: "MOBILE_MONEY",
    Commande.MODE_MTN: "MOBILE_MONEY",
    Commande.MODE_WAVE: "ALL",
}


class ErreurPaiement(Exception):
    """Le paiement n'a pas pu être initialisé auprès de l'agrégateur."""


# ===================================
# FOURNISSEURS
# ===================================


class CinetPay:
    URL_PAIEMENT = "https://api-checkout.cinetpay.com/v2/payment"
    URL_VERIFICATION = "https://api-checkout.cinetpay.com/v2/payment/check"

    def __init__(self, api_key, site_id):
        self.api_key = api_key
        self.site_id = site_id

    def _appeler(self, url, donnees):
        requete = urllib.request.Request(
            url,
            data=json.dumps(donnees).encode(),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(requete, timeout=20) as reponse:
                return json.loads(reponse.read().decode())
        except urllib.error.HTTPError as erreur:
            # CinetPay renvoie aussi du JSON sur les codes d'erreur HTTP
            try:
                return json.loads(erreur.read().decode())
            except ValueError:
                raise ErreurPaiement(f"CinetPay a répondu {erreur.code}") from erreur
        except (urllib.error.URLError, TimeoutError, ValueError) as erreur:
            raise ErreurPaiement("CinetPay est injoignable") from erreur

    def initialiser(self, commande, request):
        prenom, _, nom = commande.nom_complet.partition(" ")
        reponse = self._appeler(self.URL_PAIEMENT, {
            "apikey": self.api_key,
            "site_id": self.site_id,
            "transaction_id": commande.transaction_id,
            "amount": commande.total,
            "currency": "XOF",
            "description": f"Commande Computer Store n°{commande.pk}",
            "notify_url": request.build_absolute_uri(reverse("boutique:paiement_notification")),
            "return_url": request.build_absolute_uri(reverse("boutique:paiement_retour")),
            "channels": CANAUX_CINETPAY.get(commande.mode_paiement, "ALL"),
            "lang": "fr",
            "customer_name": nom or prenom,
            "customer_surname": prenom,
            "customer_phone_number": commande.telephone,
            "customer_email": commande.email or "",
            "customer_address": commande.adresse,
            "customer_city": "Abidjan",
            "customer_country": "CI",
            "metadata": str(commande.pk),
        })
        if str(reponse.get("code")) != "201":
            logger.error("Initialisation CinetPay refusée : %s", reponse)
            raise ErreurPaiement(reponse.get("description") or reponse.get("message") or "Refus de CinetPay")
        return reponse["data"]["payment_url"]

    def verifier(self, transaction_id):
        """Renvoie (statut, moyen, montant, devise) ; statut parmi "paye", "echoue", "attente"."""
        reponse = self._appeler(self.URL_VERIFICATION, {
            "apikey": self.api_key,
            "site_id": self.site_id,
            "transaction_id": transaction_id,
        })
        donnees = reponse.get("data") or {}
        statut = donnees.get("status", "")
        moyen = donnees.get("payment_method") or ""
        montant, devise = donnees.get("amount"), donnees.get("currency")
        if statut == "ACCEPTED":
            return Commande.PAIEMENT_PAYE, moyen, montant, devise
        if statut in {"REFUSED", "CANCELED", "CANCELLED", "FAILED"}:
            return Commande.PAIEMENT_ECHOUE, moyen, montant, devise
        return Commande.PAIEMENT_EN_ATTENTE, moyen, montant, devise


class Simulation:
    """Faux agrégateur pour le développement : aucune transaction réelle."""

    def initialiser(self, commande, request):
        return reverse("boutique:paiement_simulation", args=[commande.transaction_id])

    def verifier(self, transaction_id):
        commande = Commande.objects.filter(transaction_id=transaction_id).first()
        if commande is None:
            return Commande.PAIEMENT_ECHOUE, "", None, None
        return commande.statut_paiement, commande.operateur, commande.total, "XOF"


def fournisseur():
    """CinetPay si les clés sont configurées ; sinon la simulation, mais UNIQUEMENT
    en développement (PAIEMENT_MODE_TEST). Sur le vrai site sans clés : None,
    le paiement Mobile Money n'est alors tout simplement pas proposé."""
    if settings.CINETPAY_API_KEY and settings.CINETPAY_SITE_ID:
        return CinetPay(settings.CINETPAY_API_KEY, settings.CINETPAY_SITE_ID)
    if settings.PAIEMENT_MODE_TEST:
        return Simulation()
    return None


def mobile_money_disponible():
    return fournisseur() is not None


def mode_simulation():
    return isinstance(fournisseur(), Simulation)


def _fournisseur_ou_erreur():
    service = fournisseur()
    if service is None:
        raise ErreurPaiement("Paiement Mobile Money non configuré (clés CinetPay manquantes).")
    return service


# ===================================
# LOGIQUE COMMUNE
# ===================================


def _deduire_stock(commande):
    if commande.stock_deduit:
        return
    for ligne in commande.lignes.all():
        if ligne.produit_id:
            Produit.objects.filter(pk=ligne.produit_id).update(
                stock=Greatest(F("stock") - ligne.quantite, 0)
            )
    commande.stock_deduit = True


def confirmer_paiement_a_la_livraison(commande):
    with transaction.atomic():
        commande = Commande.objects.select_for_update().get(pk=commande.pk)
        commande.mode_paiement = Commande.MODE_LIVRAISON
        commande.statut_paiement = Commande.PAIEMENT_A_LA_LIVRAISON
        _deduire_stock(commande)
        commande.save()
        transaction.on_commit(lambda: notifier_nouvelle_commande(commande))
    return commande


def demarrer_paiement(commande, request):
    """Prépare une nouvelle transaction et renvoie l'URL de la page de paiement."""
    commande.transaction_id = f"CS{commande.pk}-{secrets.token_hex(5).upper()}"
    commande.statut_paiement = Commande.PAIEMENT_EN_ATTENTE
    commande.save(update_fields=["transaction_id", "statut_paiement", "mode_paiement"])
    return _fournisseur_ou_erreur().initialiser(commande, request)


def _montant_correct(commande, montant, devise):
    """Le paiement doit couvrir exactement le total de la commande, en FCFA (XOF)."""
    if montant is None:
        return True  # simulation ou agrégateur qui ne renvoie pas le montant
    try:
        montant_paye = round(float(montant))
    except (TypeError, ValueError):
        return False
    return montant_paye == commande.total and (devise or "XOF").upper() == "XOF"


def appliquer_statut(transaction_id, statut, moyen="", montant=None, devise=None):
    """Met à jour la commande ; idempotent (notification + retour peuvent arriver tous les deux)."""
    with transaction.atomic():
        commande = (
            Commande.objects.select_for_update()
            .filter(transaction_id=transaction_id)
            .first()
        )
        if commande is None or commande.est_payee:
            return commande

        if statut == Commande.PAIEMENT_PAYE and not _montant_correct(commande, montant, devise):
            logger.error(
                "Paiement refusé pour la commande %s : %s %s reçus au lieu de %s XOF",
                commande.pk, montant, devise, commande.total,
            )
            statut = Commande.PAIEMENT_ECHOUE

        if statut == Commande.PAIEMENT_PAYE:
            commande.statut_paiement = Commande.PAIEMENT_PAYE
            commande.operateur = moyen[:30]
            commande.paye_le = timezone.now()
            _deduire_stock(commande)
            commande.save()
            transaction.on_commit(lambda: notifier_nouvelle_commande(commande))
        elif statut == Commande.PAIEMENT_ECHOUE:
            commande.statut_paiement = Commande.PAIEMENT_ECHOUE
            commande.save(update_fields=["statut_paiement"])
        return commande


def verifier_et_appliquer(transaction_id):
    statut, moyen, montant, devise = _fournisseur_ou_erreur().verifier(transaction_id)
    return appliquer_statut(transaction_id, statut, moyen, montant, devise)
