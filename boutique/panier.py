from .models import Produit

CLE_SESSION = "panier"
QUANTITE_MAX = 20


class Panier:
    """Panier stocké dans la session : {"<id produit>": quantité}."""

    def __init__(self, request):
        self.session = request.session
        self.contenu = self.session.setdefault(CLE_SESSION, {})

    def ajouter(self, produit, quantite=1):
        cle = str(produit.id)
        actuelle = self.contenu.get(cle, 0)
        self.contenu[cle] = min(actuelle + quantite, QUANTITE_MAX, produit.stock)
        self._sauver()

    def modifier(self, produit, quantite):
        cle = str(produit.id)
        if quantite <= 0:
            self.contenu.pop(cle, None)
        else:
            self.contenu[cle] = min(quantite, QUANTITE_MAX, produit.stock)
        self._sauver()

    def retirer(self, produit):
        self.contenu.pop(str(produit.id), None)
        self._sauver()

    def vider(self):
        self.session[CLE_SESSION] = {}
        self.contenu = self.session[CLE_SESSION]
        self._sauver()

    def lignes(self):
        produits = Produit.objects.filter(id__in=self.contenu.keys(), actif=True)
        for produit in produits.select_related("categorie"):
            quantite = self.contenu[str(produit.id)]
            yield {
                "produit": produit,
                "quantite": quantite,
                "sous_total": produit.prix * quantite,
            }

    @property
    def nombre_articles(self):
        return sum(self.contenu.values())

    @property
    def total(self):
        return sum(ligne["sous_total"] for ligne in self.lignes())

    def __len__(self):
        return len(self.contenu)

    def _sauver(self):
        self.session.modified = True
