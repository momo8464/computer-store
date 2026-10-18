from .models import Produit

CLE_SESSION = "panier"
QUANTITE_MAX = 20


class Panier:
    """Panier stocké dans la session : {"<id produit>": quantité}."""

    def __init__(self, request):
        self.session = request.session
        # .get() et non .setdefault() : simplement LIRE le panier ne doit pas créer
        # de session en base pour chaque visiteur (seul un ajout l'enregistre)
        self.contenu = self.session.get(CLE_SESSION, {})

    def ajouter(self, produit, quantite=1):
        self.modifier(produit, self.contenu.get(str(produit.id), 0) + quantite)

    def modifier(self, produit, quantite):
        cle = str(produit.id)
        quantite = min(quantite, QUANTITE_MAX, produit.stock)
        if quantite <= 0:
            # Quantité nulle demandée, ou produit en rupture : la ligne disparaît
            self.contenu.pop(cle, None)
        else:
            self.contenu[cle] = quantite
        self._sauver()

    def retirer(self, produit):
        self.contenu.pop(str(produit.id), None)
        self._sauver()

    def vider(self):
        self.contenu = {}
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
        if not self.contenu:
            return 0  # panier vide : aucune requête en base
        return sum(ligne["quantite"] for ligne in self.lignes())

    @property
    def total(self):
        return sum(ligne["sous_total"] for ligne in self.lignes())

    def __len__(self):
        return len(self.contenu)

    def _sauver(self):
        # Ré-assigner le dictionnaire marque la session comme modifiée
        self.session[CLE_SESSION] = self.contenu
