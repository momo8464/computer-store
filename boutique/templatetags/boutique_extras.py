from django import template

register = template.Library()


@register.filter
def fcfa(valeur):
    """12000 -> "12 000 FCFA" (espace insécable comme séparateur de milliers)."""
    try:
        montant = int(valeur)
    except (TypeError, ValueError):
        return valeur
    return f"{montant:,}".replace(",", " ") + " FCFA"


@register.filter
def modulo(valeur, n):
    return int(valeur) % int(n)
