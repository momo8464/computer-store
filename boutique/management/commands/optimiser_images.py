from pathlib import Path

from django.core.management.base import BaseCommand

from boutique.images import optimiser_champ_image
from boutique.models import Produit


class Command(BaseCommand):
    help = "Convertit en WebP les images de produits déjà en ligne (les nouvelles le sont automatiquement)."

    def handle(self, *args, **options):
        avant_total = apres_total = 0
        for produit in Produit.objects.all():
            if not produit.image:
                continue
            ancien = produit.image.name
            ancien_chemin = Path(produit.image.path)
            avant = ancien_chemin.stat().st_size if ancien_chemin.exists() else 0
            if not optimiser_champ_image(produit.image):
                continue
            produit.save(update_fields=["image"])
            apres = produit.image.size
            # L'ancien fichier n'est plus utilisé par aucun produit
            if not Produit.objects.filter(image=ancien).exists():
                produit.image.storage.delete(ancien)
            avant_total += avant
            apres_total += apres
            self.stdout.write(f"{produit.nom} : {avant // 1024} Ko -> {apres // 1024} Ko")
        if avant_total:
            gain = 100 - round(apres_total * 100 / avant_total)
            self.stdout.write(self.style.SUCCESS(
                f"Total : {avant_total // 1024} Ko -> {apres_total // 1024} Ko ({gain} % de moins)"
            ))
        else:
            self.stdout.write(self.style.SUCCESS("Toutes les images sont déjà optimisées."))
