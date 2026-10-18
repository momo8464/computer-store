from django.contrib import messages
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import paiement
from .forms import AvisForm, ChoixPaiementForm, CommandeForm, ContactForm
from .limites import limite_depassee
from .models import Categorie, Commande, LigneCommande, Produit
from .notifications import notifier_nouvel_avis
from .panier import Panier
from .whatsapp import lien_whatsapp_produit


def _avec_notes(produits):
    """Ajoute la note moyenne et le nombre d'avis publiés à chaque produit."""
    publies = Q(avis__approuve=True)
    return produits.annotate(
        note_moyenne=Avg("avis__note", filter=publies),
        nb_avis=Count("avis", filter=publies),
    )


def _produits_filtres(request):
    produits = _avec_notes(Produit.objects.filter(actif=True).select_related("categorie"))
    categorie = request.GET.get("categorie", "")
    recherche = request.GET.get("q", "").strip()
    if categorie:
        produits = produits.filter(categorie__slug=categorie)
    if recherche:
        produits = produits.filter(
            Q(nom__icontains=recherche)
            | Q(description__icontains=recherche)
            | Q(categorie__nom__icontains=recherche)
        )
    return produits, categorie, recherche


def accueil(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            if form.cleaned_data.get("site_web"):
                # Robot pris au piège : on fait comme si tout s'était bien passé
                return redirect(reverse("boutique:accueil") + "#contact")
            # Seuls les messages valides comptent dans la limite (une erreur de saisie ne pénalise pas)
            if limite_depassee(request, "contact", maximum=5):
                messages.error(request, "Trop de messages envoyés. Réessayez dans une heure ou appelez-nous.")
                return redirect(reverse("boutique:accueil") + "#contact")
            contact = form.save()
            messages.success(
                request,
                f"Merci {contact.prenom} ! Votre message a bien été envoyé, "
                "nous vous répondrons rapidement.",
            )
            return redirect(reverse("boutique:accueil") + "#contact")
        messages.error(request, "Le formulaire contient des erreurs. Merci de les corriger.")
    else:
        form = ContactForm()

    produits, categorie, recherche = _produits_filtres(request)
    contexte = {
        "produits": produits,
        "categories": Categorie.objects.filter(produits__actif=True).distinct(),
        "categorie_active": categorie,
        "recherche": recherche,
        "form": form,
        "stats": {
            "produits": Produit.objects.filter(actif=True).count(),
            "categories": Categorie.objects.count(),
            "commandes": Commande.objects.filter(
                statut_paiement__in=[Commande.PAIEMENT_PAYE, Commande.PAIEMENT_A_LA_LIVRAISON]
            ).count(),
        },
    }
    return render(request, "boutique/accueil.html", contexte)


def produit_detail(request, slug):
    produit = get_object_or_404(
        _avec_notes(Produit.objects.select_related("categorie").prefetch_related("photos")),
        slug=slug,
        actif=True,
    )
    deja_note = produit.pk in request.session.get("avis_deposes", [])

    if request.method == "POST":
        form = AvisForm(request.POST)
        if deja_note:
            messages.info(request, "Vous avez déjà donné votre avis sur ce produit, merci !")
            return redirect(produit.get_absolute_url() + "#avis")
        if form.is_valid():
            if limite_depassee(request, "avis", maximum=5):
                messages.error(request, "Trop d'avis envoyés depuis votre connexion. Réessayez plus tard.")
                return redirect(produit.get_absolute_url() + "#avis")
            # Champ piège invisible : seuls les robots le remplissent
            if not form.cleaned_data.get("site_web"):
                avis = form.save(commit=False)
                avis.produit = produit
                avis.save()
                request.session["avis_deposes"] = request.session.get("avis_deposes", []) + [produit.pk]
                notifier_nouvel_avis(avis)
            messages.success(
                request, "Merci pour votre avis ! Il sera publié après une rapide vérification."
            )
            return redirect(produit.get_absolute_url() + "#avis")
        messages.error(request, "Votre avis est incomplet : vérifiez la note et le commentaire.")
    else:
        form = AvisForm()

    avis_publies = produit.avis.filter(approuve=True)
    repartition = {n: 0 for n in range(5, 0, -1)}
    for note in avis_publies.values_list("note", flat=True):
        repartition[note] += 1

    similaires = (
        _avec_notes(Produit.objects.filter(actif=True, categorie=produit.categorie))
        .exclude(pk=produit.pk)
        .select_related("categorie")[:3]
    )
    return render(
        request,
        "boutique/produit_detail.html",
        {
            "produit": produit,
            # Photo principale puis photos de la galerie : [(image, légende), ...]
            "galerie": [(produit.image, produit.nom)]
            + [(photo.image, photo.legende or produit.nom) for photo in produit.photos.all()],
            "avis_publies": avis_publies,
            "repartition": [
                (note, nombre, round(nombre * 100 / produit.nb_avis) if produit.nb_avis else 0)
                for note, nombre in repartition.items()
            ],
            "form_avis": form,
            "deja_note": deja_note,
            "similaires": similaires,
            "lien_whatsapp": lien_whatsapp_produit(request, produit),
        },
    )


def _retour(request, defaut):
    suivant = request.POST.get("suivant", "")
    if suivant and url_has_allowed_host_and_scheme(
        suivant, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(suivant)
    return redirect(defaut)


@require_POST
def panier_ajouter(request, produit_id):
    produit = get_object_or_404(Produit, pk=produit_id, actif=True)
    if not produit.en_stock:
        messages.error(request, f"« {produit.nom} » est en rupture de stock.")
    else:
        Panier(request).ajouter(produit)
        messages.success(request, f"« {produit.nom} » a été ajouté à votre panier.")
    return _retour(request, "boutique:panier")


@require_POST
def panier_modifier(request, produit_id):
    produit = get_object_or_404(Produit, pk=produit_id)
    try:
        quantite = int(request.POST.get("quantite", 1))
    except ValueError:
        quantite = 1
    Panier(request).modifier(produit, quantite)
    return redirect("boutique:panier")


@require_POST
def panier_retirer(request, produit_id):
    produit = get_object_or_404(Produit, pk=produit_id)
    Panier(request).retirer(produit)
    messages.info(request, f"« {produit.nom} » a été retiré du panier.")
    return redirect("boutique:panier")


def _lancer_paiement(request, commande):
    """Paiement à la livraison : commande validée tout de suite.
    Mobile Money : redirection vers la page de paiement (CinetPay ou simulation)."""
    if not commande.est_mobile_money:
        paiement.confirmer_paiement_a_la_livraison(commande)
        return redirect("boutique:commande_confirmee")
    try:
        return redirect(paiement.demarrer_paiement(commande, request))
    except paiement.ErreurPaiement:
        messages.error(
            request,
            "Le service de paiement est momentanément indisponible. "
            "Réessayez ou choisissez le paiement à la livraison.",
        )
        return redirect("boutique:paiement_echec")


def _commande_en_cours(request):
    commande_id = request.session.get("derniere_commande")
    if not commande_id:
        return None
    return Commande.objects.prefetch_related("lignes").filter(pk=commande_id).first()


def _stock_manquant(lignes):
    """Relit le stock (verrouillé jusqu'à la fin de la transaction) au moment de commander.
    Renvoie [(produit, quantité encore disponible), ...] pour les lignes en dépassement."""
    stocks = dict(
        Produit.objects.select_for_update()
        .filter(pk__in=[ligne["produit"].pk for ligne in lignes])
        .values_list("pk", "stock")
    )
    manques = []
    for ligne in lignes:
        disponible = stocks.get(ligne["produit"].pk, 0)
        if ligne["quantite"] > disponible:
            ligne["produit"].stock = disponible
            manques.append((ligne["produit"], disponible))
    return manques


def panier(request):
    panier = Panier(request)
    lignes = list(panier.lignes())
    total = sum(ligne["sous_total"] for ligne in lignes)

    if request.method == "POST":
        form = CommandeForm(request.POST, mobile_money=paiement.mobile_money_disponible())
        if not lignes:
            messages.error(request, "Votre panier est vide.")
        elif form.is_valid():
            # Seules les commandes valides comptent dans la limite
            if limite_depassee(request, "commande", maximum=10):
                messages.error(
                    request,
                    "Trop de commandes passées depuis votre connexion. "
                    "Contactez-nous sur WhatsApp si vous avez besoin d'aide.",
                )
                return redirect("boutique:panier")
            with transaction.atomic():
                manques = _stock_manquant(lignes)
                if manques:
                    # Le stock a baissé depuis l'ajout au panier (autre client…) :
                    # on ajuste le panier et on laisse le client vérifier avant de commander
                    for produit, disponible in manques:
                        panier.modifier(produit, disponible)
                        if disponible:
                            messages.warning(request, f"Il ne reste que {disponible} « {produit.nom} » : quantité ajustée.")
                        else:
                            messages.error(request, f"« {produit.nom} » vient d'être épuisé et a été retiré du panier.")
                    return redirect("boutique:panier")
                commande = form.save(commit=False)
                commande.total = total
                commande.save()
                LigneCommande.objects.bulk_create(
                    LigneCommande(
                        commande=commande,
                        produit=ligne["produit"],
                        nom_produit=ligne["produit"].nom,
                        prix_unitaire=ligne["produit"].prix,
                        quantite=ligne["quantite"],
                    )
                    for ligne in lignes
                )
            panier.vider()
            request.session["derniere_commande"] = commande.pk
            return _lancer_paiement(request, commande)
    else:
        form = CommandeForm(mobile_money=paiement.mobile_money_disponible())

    return render(
        request,
        "boutique/panier.html",
        {"lignes": lignes, "total": total, "form": form, "simulation": paiement.mode_simulation()},
    )


def commande_confirmee(request):
    commande = _commande_en_cours(request)
    if commande is None:
        return redirect("boutique:accueil")
    if commande.est_mobile_money and not commande.est_payee:
        return redirect("boutique:paiement_echec")
    return render(request, "boutique/commande_confirmee.html", {"commande": commande})


# ===================================
# PAIEMENT
# ===================================


def paiement_echec(request):
    """Paiement refusé, annulé ou encore en attente : le client peut réessayer."""
    commande = _commande_en_cours(request)
    if commande is None:
        return redirect("boutique:accueil")
    if commande.est_payee or not commande.est_mobile_money:
        return redirect("boutique:commande_confirmee")
    form = ChoixPaiementForm(
        initial={"mode_paiement": commande.mode_paiement},
        mobile_money=paiement.mobile_money_disponible(),
    )
    return render(
        request,
        "boutique/paiement_echec.html",
        {"commande": commande, "form": form, "simulation": paiement.mode_simulation()},
    )


@require_POST
def commande_payer(request):
    commande = _commande_en_cours(request)
    if commande is None:
        return redirect("boutique:accueil")
    if commande.est_payee or commande.statut_paiement == Commande.PAIEMENT_A_LA_LIVRAISON:
        # Déjà payée, ou déjà validée en paiement à la livraison : rien à repayer
        return redirect("boutique:commande_confirmee")
    form = ChoixPaiementForm(request.POST, mobile_money=paiement.mobile_money_disponible())
    if not form.is_valid():
        return redirect("boutique:paiement_echec")
    commande.mode_paiement = form.cleaned_data["mode_paiement"]
    return _lancer_paiement(request, commande)


@csrf_exempt
def paiement_retour(request):
    """Page où l'agrégateur renvoie le client après le paiement.
    Le statut est revérifié côté serveur : on ne fait pas confiance aux paramètres reçus."""
    if request.method == "POST":
        # Retour en POST depuis un autre site : le cookie de session (SameSite=Lax)
        # n'est pas envoyé. On vérifie la transaction puis on se redirige en GET,
        # requête qui, elle, transporte la session du client.
        transaction_id = request.POST.get("transaction_id") or request.POST.get("cpm_trans_id")
        # On n'interroge CinetPay que pour une référence connue et pas encore payée,
        # et dans une limite raisonnable par adresse IP
        if (
            transaction_id
            and paiement.transaction_a_verifier(transaction_id)
            and not limite_depassee(request, "retour-paiement", maximum=30)
        ):
            try:
                paiement.verifier_et_appliquer(transaction_id)
            except paiement.ErreurPaiement:
                pass
        return redirect("boutique:paiement_retour")

    commande = _commande_en_cours(request)
    if commande is None or not commande.transaction_id:
        return redirect("boutique:accueil")
    try:
        commande = paiement.verifier_et_appliquer(commande.transaction_id)
    except paiement.ErreurPaiement:
        messages.warning(request, "Nous n'avons pas pu vérifier votre paiement. Réessayez dans un instant.")
        return redirect("boutique:paiement_echec")
    if commande.est_payee:
        messages.success(request, "Paiement reçu, merci !")
        return redirect("boutique:commande_confirmee")
    return redirect("boutique:paiement_echec")


@csrf_exempt
@require_POST
def paiement_notification(request):
    """Notification serveur à serveur de CinetPay (notify_url).
    On revérifie le statut auprès de CinetPay avant toute mise à jour."""
    transaction_id = request.POST.get("cpm_trans_id") or request.POST.get("transaction_id")
    # Référence inconnue ou commande déjà payée : rien à vérifier, pas d'appel à CinetPay
    if transaction_id and paiement.transaction_a_verifier(transaction_id):
        try:
            paiement.verifier_et_appliquer(transaction_id)
        except paiement.ErreurPaiement:
            # CinetPay renverra la notification plus tard
            return HttpResponse(status=503)
    return HttpResponse("OK")


def paiement_simulation(request, transaction_id):
    """Fausse page Mobile Money, disponible seulement sans clés CinetPay."""
    if not paiement.mode_simulation():
        raise Http404
    commande = paiement.commande_de_la_transaction(transaction_id)
    if commande is None:
        raise Http404
    if request.method == "POST":
        if request.POST.get("action") == "payer":
            paiement.appliquer_statut(
                transaction_id,
                Commande.PAIEMENT_PAYE,
                SIMULATION_MOYENS.get(commande.mode_paiement, "SIMULATION"),
            )
        else:
            paiement.appliquer_statut(transaction_id, Commande.PAIEMENT_ECHOUE)
        return redirect("boutique:paiement_retour")
    return render(request, "boutique/paiement_simulation.html", {"commande": commande})


# Codes renvoyés par CinetPay, reproduits en simulation
SIMULATION_MOYENS = {
    Commande.MODE_ORANGE: "OMCIV2",
    Commande.MODE_MTN: "MOMOCI",
    Commande.MODE_WAVE: "WAVECI",
}
