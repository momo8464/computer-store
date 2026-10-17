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
        """Renvoie (statut, moyen) avec statut parmi "paye", "echoue", "attente"."""
        reponse = self._appeler(self.URL_VERIFICATION, {
            "apikey": self.api_key,
            "site_id": self.site_id,
            "transaction_id": transaction_id,
        })
        donnees = reponse.get("data") or {}
        statut = donnees.get("status", "")
        moyen = donnees.get("payment_method") or ""
        if statut == "ACCEPTED":
            return Commande.PAIEMENT_PAYE, moyen
        if statut in {"REFUSED", "CANCELED", "CANCELLED", "FAILED"}:
            return Commande.PAIEMENT_ECHOUE, moyen
        return Commande.PAIEMENT_EN_ATTENTE, moyen


class Simulation:
    """Faux agrégateur pour le développement : aucune transaction réelle."""

    def initialiser(self, commande, request):
        return reverse("boutique:paiement_simulation", args=[commande.transaction_id])

    def verifier(self, transaction_id):
        commande = Commande.objects.filter(transaction_id=transaction_id).first()
        if commande is None:
            return Commande.PAIEMENT_ECHOUE, ""
        return commande.statut_paiement, commande.operateur


def fournisseur():
    if settings.CINETPAY_API_KEY and settings.CINETPAY_SITE_ID:
        return CinetPay(settings.CINETPAY_API_KEY, settings.CINETPAY_SITE_ID)
    return Simulation()


def mode_simulation():
    return isinstance(fournisseur(), Simulation)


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
    return fournisseur().initialiser(commande, request)


def appliquer_statut(transaction_id, statut, moyen=""):
    """Met à jour la commande ; idempotent (notification + retour peuvent arriver tous les deux)."""
    with transaction.atomic():
        commande = (
            Commande.objects.select_for_update()
            .filter(transaction_id=transaction_id)
            .first()
        )
        if commande is None or commande.est_payee:
            return commande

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
    statut, moyen = fournisseur().verifier(transaction_id)
    return appliquer_statut(transaction_id, statut, moyen)
