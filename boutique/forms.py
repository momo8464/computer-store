from django import forms

from .models import Commande, MessageContact


class ContactForm(forms.ModelForm):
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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["mode_paiement"].initial = Commande.MODE_ORANGE
        self.fields["mode_paiement"].label = "Moyen de paiement"


class ChoixPaiementForm(forms.Form):
    """Relancer le paiement d'une commande (autre opérateur ou paiement à la livraison)."""

    mode_paiement = forms.ChoiceField(
        label="Moyen de paiement", choices=Commande.MODES_PAIEMENT, widget=forms.RadioSelect
    )
