from .panier import Panier
from .whatsapp import lien_whatsapp


def panier(request):
    return {
        "nb_articles_panier": Panier(request).nombre_articles,
        "lien_whatsapp_general": lien_whatsapp("Bonjour Computer Store, j'ai une question."),
    }
