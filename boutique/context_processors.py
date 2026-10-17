from .panier import Panier


def panier(request):
    return {"nb_articles_panier": Panier(request).nombre_articles}
