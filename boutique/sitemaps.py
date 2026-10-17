from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Produit


class PagesSitemap(Sitemap):
    changefreq = "weekly"
    priority = 1.0

    def items(self):
        return ["boutique:accueil"]

    def location(self, item):
        return reverse(item)


class ProduitsSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Produit.objects.filter(actif=True)

    def lastmod(self, produit):
        return produit.cree_le


SITEMAPS = {"pages": PagesSitemap, "produits": ProduitsSitemap}
