from django.urls import path

from . import views

app_name = "boutique"

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("produit/<slug:slug>/", views.produit_detail, name="produit"),
    path("panier/", views.panier, name="panier"),
    path("panier/ajouter/<int:produit_id>/", views.panier_ajouter, name="panier_ajouter"),
    path("panier/modifier/<int:produit_id>/", views.panier_modifier, name="panier_modifier"),
    path("panier/retirer/<int:produit_id>/", views.panier_retirer, name="panier_retirer"),
    path("commande/confirmee/", views.commande_confirmee, name="commande_confirmee"),
    path("commande/payer/", views.commande_payer, name="commande_payer"),
    path("paiement/echec/", views.paiement_echec, name="paiement_echec"),
    path("paiement/retour/", views.paiement_retour, name="paiement_retour"),
    path("paiement/notification/", views.paiement_notification, name="paiement_notification"),
    path("paiement/simulation/<str:transaction_id>/", views.paiement_simulation, name="paiement_simulation"),
]
