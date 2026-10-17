from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand

from boutique.models import Categorie, Produit

PRODUITS = [
    {
        "nom": "Souris Gaming RGB sans fil",
        "categorie": "Gaming",
        "description": "Une souris sans fil pensée pour la fluidité, "
        "agréable au toucher et éclairée en RGB.",
        "prix": 10000,
        "image": "61qN9d08hgL._AC_SL1500_.jpg",
        "badge": Produit.BADGE_NOUVEAU,
    },
    {
        "nom": "Souris Gaming RGB",
        "categorie": "Gaming",
        "description": "Une solution polyvalente pour le travail, les études et le gaming.",
        "prix": 13000,
        "image": "61rrbeZa4WL._AC_.jpg",
    },
    {
        "nom": "Desktop Home",
        "categorie": "Ordinateur de bureau",
        "description": "Un ordinateur de bureau conçu pour une utilisation quotidienne.",
        "prix": 200000,
        "image": "Desktop-Computer-PNG-Free-Download.png",
    },
    {
        "nom": "Souris filaire simple",
        "categorie": "Accessoires",
        "description": "Une souris filaire simple, utile et facile à utiliser.",
        "prix": 5000,
        "image": "OIP.webp",
        "badge": Produit.BADGE_PROMO,
    },
    {
        "nom": "PC Moderne",
        "categorie": "Polyvalent",
        "description": "Une machine polyvalente pour le travail, les études et le divertissement.",
        "prix": 340000,
        "image": "ordinateur.png",
    },
    {
        "nom": "Ordinateur bureau Performance",
        "categorie": "Ordinateur de bureau",
        "description": "Une configuration destinée aux utilisateurs "
        "recherchant davantage de performances.",
        "prix": 260000,
        "image": "pc.png",
    },
]


class Command(BaseCommand):
    help = "Charge les produits de démonstration de Computer Store (sans doublons)."

    def handle(self, *args, **options):
        dossier_images = Path(settings.BASE_DIR) / "static" / "img"
        crees = 0
        for ordre, donnees in enumerate(PRODUITS):
            if Produit.objects.filter(nom=donnees["nom"]).exists():
                continue
            categorie, _ = Categorie.objects.get_or_create(nom=donnees["categorie"])
            produit = Produit(
                nom=donnees["nom"],
                categorie=categorie,
                description=donnees["description"],
                prix=donnees["prix"],
                badge=donnees.get("badge", ""),
                ordre=ordre,
            )
            with open(dossier_images / donnees["image"], "rb") as fichier:
                produit.image.save(donnees["image"], File(fichier), save=False)
            produit.save()
            crees += 1
        self.stdout.write(self.style.SUCCESS(f"{crees} produit(s) ajouté(s)."))
