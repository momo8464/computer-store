from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from . import paiement
from django.core.exceptions import ValidationError

from .models import Avis, Categorie, Commande, MessageContact, PhotoProduit, Produit

# GIF 1×1 pour l'image obligatoire des produits
GIF = (
    b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00"
    b"\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
)

CLIENT = {
    "nom_complet": "Awa Traoré",
    "telephone": "0700000000",
    "email": "awa@example.com",
    "adresse": "Cocody, Abidjan",
}


@override_settings(
    CINETPAY_API_KEY="",
    CINETPAY_SITE_ID="",
    PAIEMENT_MODE_TEST=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    BOUTIQUE_EMAILS_ALERTE=["boutique@example.com"],
    MEDIA_ROOT="media_tests",
)
class ParcoursCommandeTests(TestCase):
    def setUp(self):
        cache.clear()  # remet à zéro les compteurs anti-spam
        categorie = Categorie.objects.create(nom="Gaming")
        self.produit = Produit.objects.create(
            nom="Souris test",
            categorie=categorie,
            description="Une souris.",
            prix=10000,
            stock=5,
            image=SimpleUploadedFile("souris.gif", GIF, content_type="image/gif"),
        )

    def tearDown(self):
        self.produit.image.delete(save=False)

    def commander(self, mode, quantite=2):
        self.client.post(reverse("boutique:panier_ajouter", args=[self.produit.pk]))
        if quantite > 1:
            self.client.post(
                reverse("boutique:panier_modifier", args=[self.produit.pk]), {"quantite": quantite}
            )
        # Les e-mails partent après validation de la transaction (on_commit)
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("boutique:panier"), {**CLIENT, "mode_paiement": mode})

    def test_paiement_a_la_livraison_valide_tout_de_suite(self):
        reponse = self.commander(Commande.MODE_LIVRAISON)

        self.assertRedirects(reponse, reverse("boutique:commande_confirmee"))
        commande = Commande.objects.get()
        self.assertEqual(commande.statut_paiement, Commande.PAIEMENT_A_LA_LIVRAISON)
        self.produit.refresh_from_db()
        self.assertEqual(self.produit.stock, 3)
        # Alerte boutique + confirmation client
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[0].to, ["boutique@example.com"])
        self.assertEqual(mail.outbox[1].to, ["awa@example.com"])

    def test_mobile_money_paye_en_simulation(self):
        reponse = self.commander(Commande.MODE_ORANGE)

        commande = Commande.objects.get()
        url_simulation = reverse("boutique:paiement_simulation", args=[commande.transaction_id])
        self.assertRedirects(reponse, url_simulation)
        # Rien n'est validé tant que le client n'a pas payé
        self.assertEqual(commande.statut_paiement, Commande.PAIEMENT_EN_ATTENTE)
        self.produit.refresh_from_db()
        self.assertEqual(self.produit.stock, 5)
        self.assertEqual(len(mail.outbox), 0)

        with self.captureOnCommitCallbacks(execute=True):
            reponse = self.client.post(url_simulation, {"action": "payer"}, follow=True)

        self.assertRedirects(reponse, reverse("boutique:commande_confirmee"))
        commande.refresh_from_db()
        self.assertTrue(commande.est_payee)
        self.assertEqual(commande.operateur, "OMCIV2")
        self.produit.refresh_from_db()
        self.assertEqual(self.produit.stock, 3)
        self.assertEqual(len(mail.outbox), 2)

    def test_paiement_annule_puis_relance_a_la_livraison(self):
        self.commander(Commande.MODE_WAVE)
        commande = Commande.objects.get()
        url_simulation = reverse("boutique:paiement_simulation", args=[commande.transaction_id])

        reponse = self.client.post(url_simulation, {"action": "annuler"}, follow=True)

        self.assertRedirects(reponse, reverse("boutique:paiement_echec"))
        commande.refresh_from_db()
        self.assertEqual(commande.statut_paiement, Commande.PAIEMENT_ECHOUE)
        self.assertEqual(len(mail.outbox), 0)

        reponse = self.client.post(reverse("boutique:commande_payer"), {"mode_paiement": "livraison"})

        self.assertRedirects(reponse, reverse("boutique:commande_confirmee"))
        commande.refresh_from_db()
        self.assertEqual(commande.statut_paiement, Commande.PAIEMENT_A_LA_LIVRAISON)
        self.produit.refresh_from_db()
        self.assertEqual(self.produit.stock, 3)

    def test_confirmation_inaccessible_si_non_paye(self):
        self.commander(Commande.MODE_MTN)
        reponse = self.client.get(reverse("boutique:commande_confirmee"))
        self.assertRedirects(reponse, reverse("boutique:paiement_echec"))

    def test_paiement_traite_une_seule_fois(self):
        self.commander(Commande.MODE_MTN)
        commande = Commande.objects.get()

        with self.captureOnCommitCallbacks(execute=True):
            paiement.appliquer_statut(commande.transaction_id, Commande.PAIEMENT_PAYE, "MOMOCI")
            paiement.appliquer_statut(commande.transaction_id, Commande.PAIEMENT_PAYE, "MOMOCI")

        self.produit.refresh_from_db()
        self.assertEqual(self.produit.stock, 3)
        self.assertEqual(len(mail.outbox), 2)

    @override_settings(CINETPAY_API_KEY="cle", CINETPAY_SITE_ID="123")
    def test_notification_cinetpay_reverifie_le_statut(self):
        commande = Commande.objects.create(
            **CLIENT, total=10000, mode_paiement=Commande.MODE_ORANGE,
            statut_paiement=Commande.PAIEMENT_EN_ATTENTE, transaction_id="CS1-TEST",
        )
        url = reverse("boutique:paiement_notification")

        # Le contenu de la notification ne suffit pas : CinetPay dit « refusé »
        with mock.patch.object(paiement.CinetPay, "verifier", return_value=(Commande.PAIEMENT_ECHOUE, "", None, None)):
            self.client.post(url, {"cpm_trans_id": "CS1-TEST", "cpm_result": "00"})
        commande.refresh_from_db()
        self.assertEqual(commande.statut_paiement, Commande.PAIEMENT_ECHOUE)

        with mock.patch.object(paiement.CinetPay, "verifier", return_value=(Commande.PAIEMENT_PAYE, "WAVECI", "10000", "XOF")):
            reponse = self.client.post(url, {"cpm_trans_id": "CS1-TEST"})
        self.assertEqual(reponse.status_code, 200)
        commande.refresh_from_db()
        self.assertTrue(commande.est_payee)

    @override_settings(CINETPAY_API_KEY="cle", CINETPAY_SITE_ID="123")
    def test_simulation_desactivee_avec_cles_cinetpay(self):
        commande = Commande.objects.create(**CLIENT, total=10000, transaction_id="CS2-TEST")
        reponse = self.client.get(reverse("boutique:paiement_simulation", args=[commande.transaction_id]))
        self.assertEqual(reponse.status_code, 404)

    def test_image_envoyee_convertie_en_webp(self):
        self.assertTrue(self.produit.image.name.endswith(".webp"))

    def test_referencement(self):
        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertIn(self.produit.get_absolute_url(), sitemap.content.decode())

        robots = self.client.get("/robots.txt").content.decode()
        # L'adresse de l'administration ne doit pas être révélée dans ce fichier public
        self.assertNotIn("admin", robots)
        self.assertIn("Disallow: /panier/", robots)
        self.assertIn("Sitemap: http://testserver/sitemap.xml", robots)

        page = self.client.get(self.produit.get_absolute_url()).content.decode()
        self.assertIn('<meta property="og:title" content="Souris test', page)
        self.assertIn('<meta property="og:image" content="http://testserver/media/', page)

    def test_page_404_personnalisee(self):
        with self.settings(DEBUG=False):
            reponse = self.client.get("/page-qui-n-existe-pas/")
        self.assertEqual(reponse.status_code, 404)
        self.assertIn("Cette page est introuvable", reponse.content.decode())

    def test_admin_previent_le_client_au_changement_de_statut(self):
        commande = Commande.objects.create(**CLIENT, total=10000)
        admin = User.objects.create_superuser("admin_test", "", "motdepasse-test")
        self.client.force_login(admin)

        self.client.post(
            reverse("admin:boutique_commande_change", args=[commande.pk]),
            {**CLIENT, "statut": "confirmee", "lignes-TOTAL_FORMS": 0, "lignes-INITIAL_FORMS": 0},
        )

        commande.refresh_from_db()
        self.assertEqual(commande.statut, "confirmee")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("confirmée", mail.outbox[0].subject)
        self.assertEqual(mail.outbox[0].to, ["awa@example.com"])


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    BOUTIQUE_EMAILS_ALERTE=["boutique@example.com"],
    BOUTIQUE_WHATSAPP="2250102030405",
    MEDIA_ROOT="media_tests",
)
class NouvellesFonctionsTests(TestCase):
    def setUp(self):
        cache.clear()  # remet à zéro les compteurs anti-spam
        categorie = Categorie.objects.create(nom="Gaming")
        self.produit = Produit.objects.create(
            nom="Clavier test",
            categorie=categorie,
            description="Un clavier.",
            prix=13000,
            prix_avant=16000,
            image=SimpleUploadedFile("clavier.gif", GIF, content_type="image/gif"),
        )
        self.url = self.produit.get_absolute_url()

    def tearDown(self):
        for photo in self.produit.photos.all():
            photo.image.delete(save=False)
        self.produit.image.delete(save=False)

    def deposer_avis(self, **donnees):
        valeurs = {"note": 4, "nom": "Awa", "commentaire": "Très bon clavier.", "site_web": ""}
        valeurs.update(donnees)
        return self.client.post(self.url, valeurs)

    # --- Prix barrés ---

    def test_promotion_calculee_et_affichee(self):
        self.assertTrue(self.produit.en_promo)
        self.assertEqual(self.produit.reduction_pourcent, 19)
        self.assertEqual(self.produit.economie, 3000)

        page = self.client.get(self.url).content.decode()
        self.assertIn("-19 %", page)
        self.assertIn("16 000 FCFA</s>", page)
        self.assertIn("Vous économisez 3 000 FCFA", page)

    def test_ancien_prix_doit_etre_plus_eleve(self):
        self.produit.prix_avant = 12000
        with self.assertRaises(ValidationError):
            self.produit.full_clean()

    def test_sans_ancien_prix_pas_de_promotion(self):
        self.produit.prix_avant = None
        self.assertFalse(self.produit.en_promo)
        self.assertEqual(self.produit.reduction_pourcent, 0)

    # --- Galerie photos ---

    def test_galerie_affiche_toutes_les_photos(self):
        PhotoProduit.objects.create(
            produit=self.produit, legende="Vue de dessus",
            image=SimpleUploadedFile("dessus.gif", GIF, content_type="image/gif"),
        )
        photo = self.produit.photos.get()
        self.assertTrue(photo.image.name.endswith(".webp"))

        page = self.client.get(self.url).content.decode()
        self.assertIn('id="photo-2"', page)
        self.assertIn('alt="Vue de dessus"', page)
        self.assertIn("galerie-vignettes", page)

    def test_une_seule_photo_sans_vignettes(self):
        page = self.client.get(self.url).content.decode()
        self.assertNotIn('class="galerie-vignettes"', page)

    # --- Avis clients ---

    def test_avis_en_attente_de_moderation(self):
        reponse = self.deposer_avis()

        self.assertRedirects(reponse, self.url + "#avis", fetch_redirect_response=False)
        avis = Avis.objects.get()
        self.assertFalse(avis.approuve)
        # Pas encore visible sur le site, mais la boutique est prévenue
        self.assertNotIn("Très bon clavier.", self.client.get(self.url).content.decode())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("4/5", mail.outbox[0].subject)

    def test_avis_publie_compte_dans_la_moyenne(self):
        Avis.objects.create(produit=self.produit, nom="A", note=5, commentaire="Top", approuve=True)
        Avis.objects.create(produit=self.produit, nom="B", note=4, commentaire="Bien", approuve=True)
        Avis.objects.create(produit=self.produit, nom="C", note=1, commentaire="Spam", approuve=False)

        page = self.client.get(self.url).content.decode()
        self.assertIn("4,5", page)
        self.assertIn("2 avis", page)
        self.assertNotIn("Spam", page)
        accueil = self.client.get(reverse("boutique:accueil")).content.decode()
        self.assertIn("4,5 (2 avis)", accueil)

    def test_un_seul_avis_par_visiteur(self):
        self.deposer_avis()
        self.deposer_avis(commentaire="Deuxième avis")
        self.assertEqual(Avis.objects.count(), 1)

    def test_robot_piege_par_le_champ_cache(self):
        self.deposer_avis(site_web="http://spam.example")
        self.assertEqual(Avis.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_avis_sans_note_refuse(self):
        reponse = self.deposer_avis(note="")
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Avis.objects.count(), 0)

    # --- WhatsApp ---

    def test_liens_whatsapp(self):
        page = self.client.get(self.url).content.decode()
        self.assertIn("https://wa.me/2250102030405?text=", page)
        # Message du produit : nom, prix et lien vers la fiche
        self.assertIn("Clavier%20test", page)
        self.assertIn("13%C2%A0000%C2%A0FCFA", page)
        self.assertIn("whatsapp-flottant", page)


@override_settings(
    CINETPAY_API_KEY="",
    CINETPAY_SITE_ID="",
    PAIEMENT_MODE_TEST=False,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    BOUTIQUE_EMAILS_ALERTE=["boutique@example.com"],
    MEDIA_ROOT="media_tests",
)
class SecuriteTests(TestCase):
    """Comportement du VRAI site : pas de clés CinetPay, pas de mode test."""

    def setUp(self):
        cache.clear()
        categorie = Categorie.objects.create(nom="Gaming")
        self.produit = Produit.objects.create(
            nom="Souris sécurité",
            categorie=categorie,
            description="Une souris.",
            prix=10000,
            stock=5,
            image=SimpleUploadedFile("souris.gif", GIF, content_type="image/gif"),
        )

    def tearDown(self):
        self.produit.image.delete(save=False)
        cache.clear()

    # --- 1. Mode test bloqué sur le vrai site ---

    def test_page_de_paiement_simulee_inaccessible(self):
        commande = Commande.objects.create(
            **CLIENT, total=10000, mode_paiement=Commande.MODE_ORANGE,
            statut_paiement=Commande.PAIEMENT_EN_ATTENTE, transaction_id="CS9-PIRATE",
        )
        url = reverse("boutique:paiement_simulation", args=[commande.transaction_id])

        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {"action": "payer"}).status_code, 404)
        commande.refresh_from_db()
        self.assertFalse(commande.est_payee)

    def test_seul_le_paiement_a_la_livraison_est_propose(self):
        self.client.post(reverse("boutique:panier_ajouter", args=[self.produit.pk]))
        page = self.client.get(reverse("boutique:panier")).content.decode()
        self.assertIn('value="livraison"', page)
        self.assertNotIn('value="orange"', page)
        self.assertNotIn("Mode test", page)

        # Même en forçant la valeur dans la requête, Orange Money est refusé
        reponse = self.client.post(reverse("boutique:panier"), {**CLIENT, "mode_paiement": "orange"})
        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(Commande.objects.exists())

    # --- 2. Administration protégée contre les essais de mots de passe ---

    def test_admin_bloquee_apres_5_mots_de_passe_faux(self):
        User.objects.create_superuser("patron", "", "le-bon-mot-de-passe-2026")
        url = reverse("admin:login")

        for _ in range(5):
            self.client.post(url, {"username": "patron", "password": "faux"})
        # Même le bon mot de passe est refusé pendant le blocage
        reponse = self.client.post(url, {"username": "patron", "password": "le-bon-mot-de-passe-2026"})

        self.assertEqual(reponse.status_code, 429)
        self.assertIn("Connexion bloquée", reponse.content.decode())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_connexion_normale_toujours_possible(self):
        User.objects.create_superuser("patron", "", "le-bon-mot-de-passe-2026")
        self.client.post(reverse("admin:login"), {"username": "patron", "password": "faux"})
        reponse = self.client.post(
            reverse("admin:login") + "?next=" + reverse("admin:index"),
            {"username": "patron", "password": "le-bon-mot-de-passe-2026"},
        )
        self.assertRedirects(reponse, reverse("admin:index"))

    # --- 3. Limites anti-spam ---

    def test_contact_limite_a_5_messages_par_heure(self):
        donnees = {
            "nom": "Test", "prenom": "Robot", "email": "robot@example.com",
            "telephone": "01", "message": "Bonjour", "site_web": "",
        }
        for _ in range(7):
            self.client.post(reverse("boutique:accueil"), donnees)
        self.assertEqual(MessageContact.objects.count(), 5)

    def test_contact_robot_pris_au_piege(self):
        self.client.post(reverse("boutique:accueil"), {
            "nom": "Test", "prenom": "Robot", "email": "robot@example.com",
            "telephone": "01", "message": "Spam", "site_web": "http://spam.example",
        })
        self.assertEqual(MessageContact.objects.count(), 0)

    def test_avis_limites_par_adresse_ip(self):
        url = self.produit.get_absolute_url()
        # Un robot qui change de session à chaque envoi reste limité par son adresse IP
        for numero in range(7):
            self.client.cookies.clear()
            self.client.post(url, {"note": 5, "nom": f"Robot {numero}", "commentaire": "Spam", "site_web": ""})
        self.assertEqual(Avis.objects.count(), 5)

    # --- 4. Montant payé vérifié ---

    def test_paiement_d_un_mauvais_montant_refuse(self):
        commande = Commande.objects.create(
            **CLIENT, total=10000, mode_paiement=Commande.MODE_ORANGE,
            statut_paiement=Commande.PAIEMENT_EN_ATTENTE, transaction_id="CS9-MONTANT",
        )
        with self.assertLogs("boutique.paiement", level="ERROR"):
            paiement.appliquer_statut("CS9-MONTANT", Commande.PAIEMENT_PAYE, "OMCIV2", "100", "XOF")
        commande.refresh_from_db()
        self.assertFalse(commande.est_payee)
        self.produit.refresh_from_db()
        self.assertEqual(self.produit.stock, 5)

    def test_paiement_dans_une_autre_devise_refuse(self):
        Commande.objects.create(
            **CLIENT, total=10000, mode_paiement=Commande.MODE_WAVE,
            statut_paiement=Commande.PAIEMENT_EN_ATTENTE, transaction_id="CS9-DEVISE",
        )
        with self.assertLogs("boutique.paiement", level="ERROR"):
            commande = paiement.appliquer_statut("CS9-DEVISE", Commande.PAIEMENT_PAYE, "WAVECI", "10000", "USD")
        self.assertFalse(commande.est_payee)

    def test_paiement_du_bon_montant_accepte(self):
        Commande.objects.create(
            **CLIENT, total=10000, mode_paiement=Commande.MODE_MTN,
            statut_paiement=Commande.PAIEMENT_EN_ATTENTE, transaction_id="CS9-BON",
        )
        commande = paiement.appliquer_statut("CS9-BON", Commande.PAIEMENT_PAYE, "MOMOCI", "10000.00", "XOF")
        self.assertTrue(commande.est_payee)
