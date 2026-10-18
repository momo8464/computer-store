from django import forms

from .models import Avis, Commande, MessageContact


class ContactForm(forms.ModelForm):
    # Champ piège invisible pour les humains : s'il est rempli, c'est un robot
    site_web = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "tabindex": "-1", "autocomplete": "off",
    }))

    class Meta:
        model = MessageContact
        fields = ["nom", "prenom", "email", "telephone", "message"]
        widgets = {
            "nom": forms.TextInput(attrs={"placeholder": "Votre nom", "autocomplete": "family-name"}),
            "prenom": forms.TextInput(attrs={"placeholder": "Votre prénom", "autocomplete": "given-name"}),
            "email": forms.EmailInput(attrs={"placeholder": "exemple@email.com", "autocomplete": "email"}),
            "telephone": forms.TextInput(
                attrs={"type": "tel", "placeholder": "+225 05 84 64 34 99", "autocomplete": "tel"}
            ),
            "message": forms.Textarea(attrs={"rows": 5, "placeholder": "Écrivez votre message..."}),
        }


class CommandeForm(forms.ModelForm):
    class Meta:
        model = Commande
        fields = ["nom_complet", "telephone", "email", "adresse", "mode_paiement"]
        widgets = {
            "mode_paiement": forms.RadioSelect,
            "nom_complet": forms.TextInput(attrs={"placeholder": "Prénom et nom", "autocomplete": "name"}),
            "telephone": forms.TextInput(
                attrs={"type": "tel", "placeholder": "+225 05 84 64 34 99", "autocomplete": "tel"}
            ),
            "email": forms.EmailInput(attrs={"placeholder": "Facultatif", "autocomplete": "email"}),
            "adresse": forms.TextInput(
                attrs={"placeholder": "Ville, quartier, repère", "autocomplete": "street-address"}
            ),
        }

    def __init__(self, *args, mobile_money=True, **kwargs):
        super().__init__(*args, **kwargs)
        champ = self.fields["mode_paiement"]
        champ.label = "Moyen de paiement"
        champ.initial = Commande.MODE_ORANGE if mobile_money else Commande.MODE_LIVRAISON
        if not mobile_money:
            champ.choices = _sans_mobile_money()


class ChoixPaiementForm(forms.Form):
    """Relancer le paiement d'une commande (autre opérateur ou paiement à la livraison)."""

    mode_paiement = forms.ChoiceField(
        label="Moyen de paiement", choices=Commande.MODES_PAIEMENT, widget=forms.RadioSelect
    )

    def __init__(self, *args, mobile_money=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not mobile_money:
            self.fields["mode_paiement"].choices = _sans_mobile_money()


def _sans_mobile_money():
    return [(valeur, nom) for valeur, nom in Commande.MODES_PAIEMENT if valeur == Commande.MODE_LIVRAISON]


class AvisForm(forms.ModelForm):
    # Champ piège invisible pour les humains : s'il est rempli, c'est un robot
    site_web = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "tabindex": "-1", "autocomplete": "off",
    }))

    class Meta:
        model = Avis
        fields = ["note", "nom", "commentaire"]
        widgets = {
            "note": forms.RadioSelect,
            "nom": forms.TextInput(attrs={"placeholder": "Ex. Awa", "autocomplete": "given-name"}),
            "commentaire": forms.Textarea(attrs={
                "rows": 4, "maxlength": 1000,
                "placeholder": "Qu'avez-vous pensé de ce produit ?",
            }),
        }
        labels = {"note": "Votre note", "commentaire": "Votre avis"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Pas de choix vide « --------- » parmi les étoiles
        self.fields["note"].choices = Avis.NOTES
