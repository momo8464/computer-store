from django import template
from django.db.models import Sum

from boutique.models import Avis, Commande, MessageContact, Produit

register = template.Library()

SEUIL_STOCK_FAIBLE = 3


@register.simple_tag
def tableau_de_bord():
    """Chiffres et listes affichés en haut de l'accueil de l'administration."""
    # Une commande Mobile Money non payée (en attente / échouée) n'est pas une vraie vente
    commandes_valides = Commande.objects.exclude(statut="annulee").filter(
        statut_paiement__in=[Commande.PAIEMENT_PAYE, Commande.PAIEMENT_A_LA_LIVRAISON]
    )
    return {
        "produits_actifs": Produit.objects.filter(actif=True).count(),
        "stock_faible": Produit.objects.filter(actif=True, stock__lte=SEUIL_STOCK_FAIBLE).order_by("stock")[:5],
        "commandes_nouvelles": commandes_valides.filter(statut="nouvelle").count(),
        "paiements_recus": Commande.objects.filter(statut_paiement=Commande.PAIEMENT_PAYE).count(),
        "chiffre_affaires": commandes_valides.aggregate(total=Sum("total"))["total"] or 0,
        "messages_non_lus": MessageContact.objects.filter(lu=False).count(),
        "dernieres_commandes": Commande.objects.all()[:5],
        "derniers_messages": MessageContact.objects.filter(lu=False)[:4],
        "seuil_stock": SEUIL_STOCK_FAIBLE,
        "avis_a_publier": Avis.objects.filter(approuve=False).select_related("produit")[:4],
        "nb_avis_a_publier": Avis.objects.filter(approuve=False).count(),
    }
