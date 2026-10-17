"""Allègement des images : conversion en WebP et redimensionnement.

Une photo PNG de 1,8 Mo devient un WebP d'environ 50 à 150 Ko,
sans différence visible à l'écran.
"""

from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

LARGEUR_MAX = 1200
QUALITE = 82


def convertir_en_webp(source, largeur_max=LARGEUR_MAX, qualite=QUALITE):
    """Renvoie les octets WebP d'une image (fichier ou chemin), redimensionnée si besoin."""
    with Image.open(source) as image:
        image = ImageOps.exif_transpose(image)  # respecte l'orientation des photos de téléphone
        if image.width > largeur_max:
            hauteur = round(image.height * largeur_max / image.width)
            image = image.resize((largeur_max, hauteur), Image.LANCZOS)
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA" if "transparency" in image.info else "RGB")
        tampon = BytesIO()
        image.save(tampon, "WEBP", quality=qualite, method=6)
    return tampon.getvalue()


def optimiser_champ_image(champ, largeur_max=LARGEUR_MAX):
    """Remplace le fichier d'un ImageField par sa version WebP (sans enregistrer le modèle).

    Renvoie True si l'image a été convertie."""
    if not champ or Path(champ.name).suffix.lower() == ".webp":
        return False
    champ.open("rb")
    try:
        donnees = convertir_en_webp(champ, largeur_max)
    finally:
        champ.close()
    nom = Path(champ.name).with_suffix(".webp").name
    champ.save(nom, ContentFile(donnees), save=False)
    return True
