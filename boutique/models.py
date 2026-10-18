from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .images import optimiser_champ_image


class Categorie(models.Model):
    nom = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    ordre = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordre", "nom"]
        verbose_name = "catégorie"

    def __str__(self):
        return self.nom

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nom)
        super().save(*args, **kwargs)


class Produit(models.Model):
    BADGE_AUCUN = ""
    BADGE_NOUVEAU = "nouveau"
    BADGE_PROMO = "promo"
    BADGES = [
        (BADGE_AUCUN, "Aucun"),
        (BADGE_NOUVEAU, "Nouveau"),
        (BADGE_PROMO, "Promo"),
    ]

    nom = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    categorie = models.ForeignKey(
        Categorie, on_delete=models.PROTECT, related_name="produits"
    )
    description = models.TextField()
    prix = models.PositiveIntegerField(help_text="Prix en FCFA")
    prix_avant = models.PositiveIntegerField(
        "ancien prix", null=True, blank=True,
        help_text="Prix avant réduction, affiché barré. Laisser vide s'il n'y a pas de promotion.",
    )
    image = models.ImageField("photo principale", upload_to="produits/")
    badge = models.CharField(max_length=10, choices=BADGES, blank=True)
    stock = models.PositiveIntegerField(default=10)
    actif = models.BooleanField(default=True)
    ordre = models.PositiveIntegerField(default=0)
    cree_le = models.DateTimeField("créé le", auto_now_add=True)

    class Meta:
        ordering = ["ordre", "-cree_le"]

    def __str__(self):
        return self.nom

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.nom) or "produit"
            slug, n = base, 2
            while Produit.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        # Nouvelle image envoyée depuis l'admin : convertie en WebP allégé
        if self.image and not self.image._committed:
            optimiser_champ_image(self.image)
        super().save(*args, **kwargs)

    def clean(self):
        if self.prix_avant is not None and self.prix is not None and self.prix_avant <= self.prix:
            raise ValidationError({"prix_avant": "L'ancien prix doit être plus élevé que le prix actuel."})

    def get_absolute_url(self):
        return reverse("boutique:produit", args=[self.slug])

    @property
    def en_stock(self):
        return self.stock > 0

    @property
    def en_promo(self):
        return bool(self.prix_avant) and self.prix_avant > self.prix

    @property
    def reduction_pourcent(self):
        """Ex. 13 000 au lieu de 16 000 -> 19 (%)."""
        if not self.en_promo:
            return 0
        return round(100 - self.prix * 100 / self.prix_avant)

    @property
    def economie(self):
        return self.prix_avant - self.prix if self.en_promo else 0


class PhotoProduit(models.Model):
    """Photos supplémentaires affichées dans la galerie de la fiche produit."""

    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="produits/galerie/")
    legende = models.CharField(
        "description de la photo", max_length=120, blank=True,
        help_text="Ex. « Vue de profil ». Lue par les lecteurs d'écran.",
    )
    ordre = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordre", "pk"]
        verbose_name = "photo"

    def __str__(self):
        return self.legende or f"Photo de {self.produit}"

    def save(self, *args, **kwargs):
        if self.image and not self.image._committed:
            optimiser_champ_image(self.image)
        super().save(*args, **kwargs)


class Avis(models.Model):
    NOTES = [(n, "★" * n) for n in range(5, 0, -1)]

    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name="avis")
    nom = models.CharField("prénom ou pseudo", max_length=60)
    note = models.PositiveSmallIntegerField(
        choices=NOTES, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    commentaire = models.TextField(max_length=1000)
    approuve = models.BooleanField(
        "publié", default=False,
        help_text="Un avis n'apparaît sur le site qu'une fois publié par l'administrateur.",
    )
    cree_le = models.DateTimeField("déposé le", auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]
        verbose_name = "avis client"
        verbose_name_plural = "avis clients"

    def __str__(self):
        return f"{self.nom} — {self.note}/5 sur {self.produit}"


class MessageContact(models.Model):
    nom = models.CharField(max_length=80)
    prenom = models.CharField("prénom", max_length=80)
    email = models.EmailField("adresse e-mail")
    telephone = models.CharField("téléphone", max_length=30)
    message = models.TextField()
    lu = models.BooleanField(default=False)
    recu_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recu_le"]
        verbose_name = "message de contact"
        verbose_name_plural = "messages de contact"

    def __str__(self):
        return f"{self.prenom} {self.nom} — {self.recu_le:%d/%m/%Y}"


class Commande(models.Model):
    STATUTS = [
        ("nouvelle", "Nouvelle"),
        ("confirmee", "Confirmée"),
        ("livree", "Livrée"),
        ("annulee", "Annulée"),
    ]

    MODE_LIVRAISON = "livraison"
    MODE_ORANGE = "orange"
    MODE_MTN = "mtn"
    MODE_WAVE = "wave"
    MODES_PAIEMENT = [
        (MODE_ORANGE, "Orange Money"),
        (MODE_MTN, "MTN Mobile Money"),
        (MODE_WAVE, "Wave"),
        (MODE_LIVRAISON, "Paiement à la livraison"),
    ]
    MODES_MOBILE_MONEY = {MODE_ORANGE, MODE_MTN, MODE_WAVE}

    PAIEMENT_A_LA_LIVRAISON = "livraison"
    PAIEMENT_EN_ATTENTE = "attente"
    PAIEMENT_PAYE = "paye"
    PAIEMENT_ECHOUE = "echoue"
    STATUTS_PAIEMENT = [
        (PAIEMENT_A_LA_LIVRAISON, "À payer à la livraison"),
        (PAIEMENT_EN_ATTENTE, "En attente de paiement"),
        (PAIEMENT_PAYE, "Payé"),
        (PAIEMENT_ECHOUE, "Paiement échoué"),
    ]

    nom_complet = models.CharField("nom complet", max_length=120)
    telephone = models.CharField("téléphone", max_length=30)
    email = models.EmailField("adresse e-mail", blank=True)
    adresse = models.CharField("adresse de livraison", max_length=255)
    total = models.PositiveIntegerField(default=0)
    statut = models.CharField(max_length=10, choices=STATUTS, default="nouvelle")
    cree_le = models.DateTimeField("créée le", auto_now_add=True)

    mode_paiement = models.CharField(
        "mode de paiement", max_length=10, choices=MODES_PAIEMENT, default=MODE_LIVRAISON
    )
    statut_paiement = models.CharField(
        "paiement", max_length=10, choices=STATUTS_PAIEMENT, default=PAIEMENT_A_LA_LIVRAISON
    )
    transaction_id = models.CharField(
        "référence de transaction", max_length=60, unique=True, null=True, blank=True
    )
    operateur = models.CharField(
        "moyen utilisé", max_length=30, blank=True,
        help_text="Moyen de paiement renvoyé par l'agrégateur (ex. OMCIV2, MOMOCI, WAVECI).",
    )
    paye_le = models.DateTimeField("payé le", null=True, blank=True)
    # Évite de retirer deux fois le stock (ex. notification + retour client)
    stock_deduit = models.BooleanField(default=False, editable=False)

    class Meta:
        ordering = ["-cree_le"]

    def __str__(self):
        return f"Commande n°{self.pk} — {self.nom_complet}"

    @property
    def est_mobile_money(self):
        return self.mode_paiement in self.MODES_MOBILE_MONEY

    @property
    def est_payee(self):
        return self.statut_paiement == self.PAIEMENT_PAYE


class TransactionPaiement(models.Model):
    """Chaque essai de paiement Mobile Money d'une commande.

    On garde TOUS les essais : si un client réessaie avec un autre opérateur alors
    que son premier paiement était seulement en retard, la confirmation tardive
    de ce premier paiement retrouve quand même sa commande."""

    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name="transactions")
    reference = models.CharField("référence", max_length=60, unique=True)
    mode_paiement = models.CharField(max_length=10, choices=Commande.MODES_PAIEMENT)
    cree_le = models.DateTimeField("créé le", auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]
        verbose_name = "essai de paiement"
        verbose_name_plural = "essais de paiement"

    def __str__(self):
        return self.reference


class LigneCommande(models.Model):
    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name="lignes")
    produit = models.ForeignKey(Produit, on_delete=models.SET_NULL, null=True)
    nom_produit = models.CharField(max_length=120)
    prix_unitaire = models.PositiveIntegerField()
    quantite = models.PositiveIntegerField()

    @property
    def sous_total(self):
        return self.prix_unitaire * self.quantite
