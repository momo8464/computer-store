"""E-mails envoyés autour des commandes.

- nouvelle commande confirmée → alerte à la boutique + récapitulatif au client
- changement de statut dans l'admin (confirmée, livrée, annulée) → e-mail au client

Un e-mail qui échoue ne doit jamais bloquer une commande : l'erreur est journalisée.
"""

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse

logger = logging.getLogger(__name__)

STATUTS_NOTIFIES = {"confirmee", "livree", "annulee"}


def _envoyer(sujet, destinataires, gabarit, contexte):
    destinataires = [d for d in destinataires if d]
    if not destinataires:
        return False
    contexte = {**contexte, "site_url": settings.SITE_URL}
    message = EmailMultiAlternatives(
        subject=sujet,
        body=render_to_string(f"boutique/emails/{gabarit}.txt", contexte),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=destinataires,
    )
    message.attach_alternative(render_to_string(f"boutique/emails/{gabarit}.html", contexte), "text/html")
    try:
        message.send()
        return True
    except Exception:
        logger.exception("Échec de l'envoi de l'e-mail « %s »", sujet)
        return False


def notifier_nouvelle_commande(commande):
    contexte = {
        "commande": commande,
        "lignes": list(commande.lignes.all()),
        "lien_admin": settings.SITE_URL + reverse("admin:boutique_commande_change", args=[commande.pk]),
    }
    _envoyer(
        f"🛒 Nouvelle commande n°{commande.pk} — {commande.total:,} FCFA".replace(",", " "),
        settings.BOUTIQUE_EMAILS_ALERTE,
        "alerte_commande",
        contexte,
    )
    _envoyer(
        f"Computer Store — votre commande n°{commande.pk}",
        [commande.email],
        "confirmation_client",
        contexte,
    )


def notifier_changement_statut(commande):
    if commande.statut not in STATUTS_NOTIFIES:
        return
    _envoyer(
        f"Computer Store — commande n°{commande.pk} : {commande.get_statut_display().lower()}",
        [commande.email],
        "statut_commande",
        {"commande": commande},
    )


def notifier_nouvel_avis(avis):
    contexte = {
        "avis": avis,
        "lien_admin": settings.SITE_URL + reverse("admin:boutique_avis_change", args=[avis.pk]),
    }
    _envoyer(
        f"⭐ Nouvel avis {avis.note}/5 sur « {avis.produit.nom} » à publier",
        settings.BOUTIQUE_EMAILS_ALERTE,
        "nouvel_avis",
        contexte,
    )
