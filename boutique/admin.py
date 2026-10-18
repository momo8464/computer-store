from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from .models import (
    Avis, Categorie, Commande, LigneCommande, MessageContact, PhotoProduit, Produit, TransactionPaiement,
)
from .notifications import STATUTS_NOTIFIES, notifier_changement_statut
from .templatetags.boutique_extras import fcfa


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ["nom", "slug", "ordre"]
    list_editable = ["ordre"]
    prepopulated_fields = {"slug": ["nom"]}


def _miniature(image, hauteur=40):
    if image:
        return format_html(
            '<img src="{}" style="height:{}px;object-fit:contain">', image.url, hauteur
        )
    return "—"


class PhotoProduitInline(admin.TabularInline):
    model = PhotoProduit
    extra = 1
    fields = ["apercu", "image", "legende", "ordre"]
    readonly_fields = ["apercu"]

    @admin.display(description="Aperçu")
    def apercu(self, obj):
        return _miniature(obj.image, 60)


class AvisInline(admin.TabularInline):
    model = Avis
    extra = 0
    fields = ["nom", "note", "commentaire", "approuve", "cree_le"]
    readonly_fields = ["nom", "note", "commentaire", "cree_le"]
    can_delete = True


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = [
        "apercu", "nom", "categorie", "prix", "prix_avant", "stock", "badge", "nb_photos", "actif", "ordre",
    ]
    list_display_links = ["apercu", "nom"]
    list_editable = ["prix", "prix_avant", "stock", "badge", "actif", "ordre"]
    list_filter = ["categorie", "badge", "actif"]
    search_fields = ["nom", "description"]
    prepopulated_fields = {"slug": ["nom"]}
    fieldsets = [
        (None, {"fields": ["nom", "slug", "categorie", "description"]}),
        ("Prix et stock", {
            "fields": ["prix", "prix_avant", "stock"],
            "description": "Remplissez « ancien prix » pour afficher une promotion (prix barré et pourcentage).",
        }),
        ("Affichage", {"fields": ["image", "badge", "actif", "ordre"]}),
    ]
    inlines = [PhotoProduitInline, AvisInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_nb_photos=Count("photos"))

    @admin.display(description="Image")
    def apercu(self, obj):
        return _miniature(obj.image)

    @admin.display(description="Photos", ordering="_nb_photos")
    def nb_photos(self, obj):
        return obj._nb_photos + 1


@admin.register(Avis)
class AvisAdmin(admin.ModelAdmin):
    list_display = ["produit", "nom", "etoiles", "extrait", "cree_le", "approuve"]
    list_editable = ["approuve"]
    list_filter = ["approuve", "note", "produit"]
    search_fields = ["nom", "commentaire", "produit__nom"]
    readonly_fields = ["cree_le"]
    actions = ["publier", "depublier"]

    @admin.display(description="Note", ordering="note")
    def etoiles(self, obj):
        return format_html('<span style="color:#f5a623;letter-spacing:2px">{}</span>{}', "★" * obj.note, "☆" * (5 - obj.note))

    @admin.display(description="Commentaire")
    def extrait(self, obj):
        return obj.commentaire[:80] + ("…" if len(obj.commentaire) > 80 else "")

    @admin.action(description="Publier les avis sélectionnés")
    def publier(self, request, queryset):
        nombre = queryset.update(approuve=True)
        self.message_user(request, f"{nombre} avis publié(s) sur le site.")

    @admin.action(description="Retirer du site les avis sélectionnés")
    def depublier(self, request, queryset):
        nombre = queryset.update(approuve=False)
        self.message_user(request, f"{nombre} avis retiré(s) du site.")


@admin.register(MessageContact)
class MessageContactAdmin(admin.ModelAdmin):
    list_display = ["prenom", "nom", "email", "telephone", "recu_le", "lu"]
    list_editable = ["lu"]
    list_filter = ["lu"]
    search_fields = ["nom", "prenom", "email", "message"]
    readonly_fields = ["recu_le"]


class LigneCommandeInline(admin.TabularInline):
    model = LigneCommande
    extra = 0
    readonly_fields = ["produit", "nom_produit", "prix_unitaire", "quantite"]
    can_delete = False


class TransactionPaiementInline(admin.TabularInline):
    model = TransactionPaiement
    extra = 0
    fields = ["reference", "mode_paiement", "cree_le"]
    readonly_fields = fields
    can_delete = False
    verbose_name_plural = "Essais de paiement Mobile Money"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    # « statut » juste après le client : la colonne à modifier reste visible sans faire défiler
    list_display = [
        "id", "nom_complet", "statut", "pastille_paiement", "total_fcfa", "mode_paiement", "telephone", "cree_le",
    ]
    list_editable = ["statut"]
    list_filter = ["statut", "statut_paiement", "mode_paiement"]
    search_fields = ["nom_complet", "telephone", "email", "transaction_id"]
    readonly_fields = [
        "total", "cree_le", "mode_paiement", "statut_paiement", "transaction_id", "operateur", "paye_le",
    ]
    fieldsets = [
        ("Client", {"fields": ["nom_complet", "telephone", "email", "adresse"]}),
        ("Commande", {"fields": ["statut", "total", "cree_le"]}),
        ("Paiement", {"fields": ["mode_paiement", "statut_paiement", "operateur", "transaction_id", "paye_le"]}),
    ]
    inlines = [LigneCommandeInline, TransactionPaiementInline]

    @admin.display(description="Total", ordering="total")
    def total_fcfa(self, obj):
        return fcfa(obj.total)

    @admin.display(description="Paiement", ordering="statut_paiement")
    def pastille_paiement(self, obj):
        return format_html(
            '<span class="pastille pastille-paiement-{}">{}</span>',
            obj.statut_paiement,
            obj.get_statut_paiement_display(),
        )

    def save_model(self, request, obj, form, change):
        # Prévient le client par e-mail quand l'admin change le statut de sa commande
        statut_precedent = None
        if change:
            statut_precedent = Commande.objects.filter(pk=obj.pk).values_list("statut", flat=True).first()
        super().save_model(request, obj, form, change)
        if change and statut_precedent != obj.statut:
            notifier_changement_statut(obj)
            if obj.email and obj.statut in STATUTS_NOTIFIES:
                self.message_user(request, f"Le client a été prévenu par e-mail ({obj.email}).")
