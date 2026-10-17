from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from . import paiement
from .models import Categorie, Commande, Produit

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
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    BOUTIQUE_EMAILS_ALERTE=["boutique@example.com"],
    MEDIA_ROOT="media_tests",
)
class ParcoursCommandeTests(TestCase):
    def setUp(self):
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
        with mock.patch.object(paiement.CinetPay, "verifier", return_value=(Commande.PAIEMENT_ECHOUE, "")):
            self.client.post(url, {"cpm_trans_id": "CS1-TEST", "cpm_result": "00"})
        commande.refresh_from_db()
        self.assertEqual(commande.statut_paiement, Commande.PAIEMENT_ECHOUE)

        with mock.patch.object(paiement.CinetPay, "verifier", return_value=(Commande.PAIEMENT_PAYE, "WAVECI")):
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
        self.assertIn("Disallow: /admin/", robots)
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
