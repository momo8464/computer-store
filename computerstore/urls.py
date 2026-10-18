from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from django.templatetags.static import static as static_url
from django.shortcuts import redirect
from django.urls import include, path, re_path
from django.views.static import serve

from boutique.sitemaps import SITEMAPS


def robots_txt(request):
    lignes = [
        "User-agent: *",
        # Pages sans intérêt pour Google. L'administration n'est volontairement PAS
        # listée ici : ce fichier est public et révélerait son adresse secrète.
        "Disallow: /panier/",
        "Disallow: /commande/",
        "Disallow: /paiement/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lignes) + "\n", content_type="text/plain")


admin.site.site_header = "Computer Store — Administration"
admin.site.site_title = "Computer Store"
admin.site.index_title = "Gestion de la boutique"

urlpatterns = [
    # Les navigateurs demandent /favicon.ico d'office : on renvoie vers le logo SVG
    # (URL calculée à la requête : en production le nom contient une empreinte)
    path("favicon.ico", lambda request: redirect(static_url("img/favicon.svg"), permanent=True)),
    # Référencement : plan du site et consignes pour les robots des moteurs de recherche
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", robots_txt),
    path(settings.ADMIN_URL, admin.site.urls),
    path("", include("boutique.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif settings.SERVIR_MEDIA:
    # static() ne fonctionne qu'en mode debug : en production on déclare la route nous-mêmes
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
