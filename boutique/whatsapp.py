"""Liens « Discuter sur WhatsApp » (wa.me) avec un message déjà rédigé."""

from urllib.parse import quote

from django.conf import settings

from .templatetags.boutique_extras import fcfa


def lien_whatsapp(message=""):
    lien = f"https://wa.me/{settings.BOUTIQUE_WHATSAPP}"
    return f"{lien}?text={quote(message)}" if message else lien


def lien_whatsapp_produit(request, produit):
    message = (
        f"Bonjour Computer Store, je suis intéressé(e) par « {produit.nom} » "
        f"à {fcfa(produit.prix)}. Est-il disponible ?\n"
        f"{request.build_absolute_uri(produit.get_absolute_url())}"
    )
    return lien_whatsapp(message)
