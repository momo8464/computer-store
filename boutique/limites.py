"""Limite le nombre d'envois d'un formulaire par adresse IP (anti-spam).

Exemple : 5 avis par heure et par adresse IP au maximum. Les compteurs sont
gardés dans le cache de Django, ils disparaissent seuls à la fin de la période.
"""

from django.conf import settings
from django.core.cache import cache


def adresse_ip(request):
    """Adresse IP du visiteur (utilisée aussi par django-axes, voir settings).

    Derrière l'hébergeur (proxy), la vraie adresse est dans X-Forwarded-For.
    Attention : le visiteur peut écrire ce qu'il veut au DÉBUT de cet en-tête ;
    seule la DERNIÈRE valeur est ajoutée par notre proxy, c'est donc la seule fiable.
    On ne lit cet en-tête que si on a déclaré être derrière un proxy."""
    if settings.FAIRE_CONFIANCE_PROXY:
        transmises = [ip.strip() for ip in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if ip.strip()]
        if transmises:
            return transmises[-1]
    return request.META.get("REMOTE_ADDR", "inconnue")


def limite_depassee(request, action, maximum, periode_secondes=3600):
    """Compte un envoi de plus et renvoie True si la limite est dépassée."""
    cle = f"limite:{action}:{adresse_ip(request)}"
    # add() ne crée le compteur que s'il n'existe pas : la durée part du 1er envoi
    cache.add(cle, 0, periode_secondes)
    try:
        nombre = cache.incr(cle)
    except ValueError:  # compteur expiré entre-temps
        cache.set(cle, 1, periode_secondes)
        nombre = 1
    return nombre > maximum
