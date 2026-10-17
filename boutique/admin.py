from django.contrib import admin
from django.utils.html import format_html

from .models import Categorie, Commande, LigneCommande, MessageContact, Produit
from .notifications import STATUTS_NOTIFIES, notifier_changement_statut


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ["nom", "slug", "ordre"]
    list_editable = ["ordre"]
    prepopulated_fields = {"slug": ["nom"]}


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ["apercu", "nom", "categorie", "prix", "stock", "badge", "actif", "ordre"]
    list_display_links = ["apercu", "nom"]
    list_editable = ["prix", "stock", "badge", "actif", "ordre"]
    list_filter = ["categorie", "badge", "actif"]
    search_fields = ["nom", "description"]
    prepopulated_fields = {"slug": ["nom"]}

    @admin.display(description="Image")
    def apercu(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:40px;object-fit:contain">', obj.image.url)
        return "—"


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


@admin.register(Commande)
class CommandeAdmin(admin.ModelAdmin):
    list_display = [
        "id", "nom_complet", "telephone", "total", "mode_paiement", "pastille_paiement", "statut", "cree_le",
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
    inlines = [LigneCommandeInline]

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
