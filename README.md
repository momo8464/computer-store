# 💻 COMPUTER STORE

Bienvenue sur **Computer Store**, un site web moderne de présentation de matériel informatique.

Le projet a été conçu avec une approche orientée **UI/UX**, afin de proposer une interface claire, moderne, responsive et agréable à utiliser.

Computer Store présente une sélection d'ordinateurs adaptés aux **études, au travail, aux projets professionnels et au divertissement**.

---

## 🚀 Version dynamique (Python / Django + motion design)

Le site fonctionne désormais avec un **backend Django** et un **motion design 100 % CSS** (aucun JavaScript).

### Lancer le site en local

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py charger_produits
python manage.py createsuperuser
python manage.py runserver
```

- Site : http://127.0.0.1:8000/
- Administration : http://127.0.0.1:8000/admin/ (produits, catégories, commandes, messages)

### Ce qui est dynamique (Django)

* 🗄️ Produits et catégories stockés en base de données, gérés depuis l'administration (image, prix, stock, badge, ordre)
* 🔎 Filtre par catégorie et recherche de produits
* 📄 Page détail pour chaque produit + produits similaires
* 🛒 Panier en session (ajouter, modifier la quantité, retirer)
* 📦 Validation de commande enregistrée en base (le stock diminue automatiquement)
* 📩 Formulaire de contact réellement enregistré, avec validation et notifications
* 📊 Chiffres clés (produits, catégories, commandes) calculés par Django

### 🛍️ Fiches produits enrichies

* **Plusieurs photos par produit** : ajoutez-les dans l'administration, en bas de la fiche du produit (section « Photos »). Sur le site, une galerie avec vignettes permet de passer d'une photo à l'autre, sans JavaScript. Les photos sont converties en WebP automatiquement.
* **Prix barrés** : remplissez « ancien prix » pour afficher le prix barré, le pourcentage de réduction (ex. -19 %) et l'économie réalisée. Laissez vide pour retirer la promotion.
* **Avis clients** : les visiteurs notent les produits de 1 à 5 étoiles. Chaque avis est **vérifié avant publication** : la boutique reçoit un e-mail, puis publie l'avis depuis l'administration (case « publié » ou action « Publier les avis sélectionnés »). La note moyenne s'affiche sur les cartes et la fiche produit. Un champ piège invisible bloque les robots, et un visiteur ne peut laisser qu'un avis par produit.
* **WhatsApp** : un bouton flottant sur toutes les pages, et un bouton « Commander sur WhatsApp » sur chaque fiche, avec un message déjà rédigé (nom du produit, prix et lien). Numéro réglable avec `BOUTIQUE_WHATSAPP`.

### 🌍 Mise en production

Le projet est prêt à être hébergé (PythonAnywhere, Render, Railway…) :

* toutes les variables à configurer sont listées dans **`.env.example`** ;
* en production (`DJANGO_DEBUG=0`), HTTPS et les cookies sécurisés s'activent automatiquement, et le site refuse de démarrer sans `DJANGO_SECRET_KEY` ;
* les fichiers statiques sont servis par **WhiteNoise** (compressés et mis en cache) ;
* pages d'erreur 404 et 500 aux couleurs du site.

Commandes à lancer sur le serveur :

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

Vérification de sécurité : `python manage.py check --deploy`

### 🔐 Sécurité

* **Paiement de test désactivé en ligne** : la fausse page Mobile Money n'existe qu'en développement. En ligne sans clés CinetPay, seul le paiement à la livraison est proposé.
* **Montant vérifié** : un paiement n'est validé que si CinetPay confirme exactement le total de la commande, en FCFA.
* **Administration protégée** : adresse secrète réglable (`DJANGO_ADMIN_URL`), et connexion bloquée 1 heure après 5 mots de passe faux (django-axes). Pour débloquer un compte : `python manage.py axes_reset`.
* **Anti-spam** : 5 messages de contact et 5 avis par heure et par adresse IP, 10 commandes par heure, et champs pièges invisibles contre les robots.

### 🗄️ Base de données

* Par défaut : **SQLite** en mode WAL (lectures et écritures simultanées mieux gérées).
* Pour supporter beaucoup de visiteurs : **PostgreSQL** (recommandé) ou **MySQL**, en définissant simplement `DATABASE_URL` et en installant le pilote indiqué dans `requirements.txt`. Le code du site ne change pas.
* ⚠️ Avec SQLite, choisissez un hébergeur qui **conserve les fichiers** (ex. PythonAnywhere) : certains hébergeurs effacent le disque à chaque mise à jour.

### ⚡ Performances et référencement

* Les images des produits sont converties automatiquement en **WebP** (−95 % de poids) dès leur envoi dans l'administration.
  Pour convertir des images plus anciennes : `python manage.py optimiser_images`
* **Plan du site** pour Google : `/sitemap.xml`, et consignes aux robots : `/robots.txt`
* Aperçu soigné quand un lien est partagé sur WhatsApp ou Facebook (image et prix du produit).
* **Menu mobile** (bouton ☰) en CSS pur, qui se referme tout seul quand on choisit une rubrique.

### 💳 Paiement Mobile Money et notifications

Le client choisit **Orange Money, MTN MoMo, Wave** ou le **paiement à la livraison** dans le panier.
Le paiement passe par l'agrégateur **CinetPay** (un seul compte pour tous les opérateurs).

* **Sans clés CinetPay** : le site est en *mode test* ; une fausse page de paiement permet de tester tout le parcours, sans débit.
* **Avec clés CinetPay** : définir les variables d'environnement puis redémarrer le serveur :

```bash
set CINETPAY_API_KEY=votre_cle_api
set CINETPAY_SITE_ID=votre_site_id
set SITE_URL=https://votre-domaine.com
```

Le statut d'un paiement est toujours **revérifié auprès de CinetPay** (on ne fait jamais confiance au navigateur).
Le stock n'est retiré qu'une fois le paiement confirmé.
L'URL de notification (`/paiement/notification/`) doit être accessible publiquement : elle ne fonctionne donc qu'une fois le site en ligne.

**E-mails envoyés automatiquement :**

* une alerte à la boutique pour chaque commande confirmée (`BOUTIQUE_EMAILS_ALERTE`, plusieurs adresses séparées par des virgules) ;
* un récapitulatif au client s'il a donné son e-mail ;
* un e-mail au client quand la commande passe à *Confirmée*, *Livrée* ou *Annulée* dans l'administration.

En local, les e-mails s'affichent dans le terminal. Pour les envoyer réellement (ex. Gmail avec un mot de passe d'application) :

```bash
set EMAIL_HOST=smtp.gmail.com
set EMAIL_HOST_USER=votre.adresse@gmail.com
set EMAIL_HOST_PASSWORD=mot_de_passe_application
set DEFAULT_FROM_EMAIL=Computer Store <votre.adresse@gmail.com>
```

Lancer les tests automatiques : `python manage.py test boutique`

### Motion design (`static/css/motion.css`)

* Transitions animées entre les pages (View Transitions) : l'image d'un produit « voyage » de la carte vers sa fiche
* Barre de progression du défilement et header qui se compacte au scroll
* Titre du hero révélé mot par mot, formes floues qui dérivent, image flottante, anneau rotatif, puces flottantes
* Bandeau défilant infini
* Apparitions des sections au scroll (scroll-driven animations)
* Compteurs animés de 0 à la valeur renvoyée par Django
* Cartes produits : reflet lumineux, zoom, badge pulsant, bouton animé
* Notifications qui glissent puis disparaissent seules, coche de commande dessinée trait par trait
* Respect du réglage « réduire les animations » (`prefers-reduced-motion`)

> Les animations liées au scroll fonctionnent dans Chrome, Edge et Safari récents. Dans les autres navigateurs, le contenu reste simplement visible sans animation.

L'ancienne version statique est conservée dans `archive/index-statique.html`.

---

## 📌 Présentation du projet

**Computer Store** est un site web de présentation de produits informatiques.

Le site permet aux utilisateurs de découvrir différents ordinateurs et de naviguer facilement entre plusieurs sections grâce à une interface simple et structurée.

Le projet contient notamment :

* 🏠 Une section d'accueil moderne avec un **Hero**
* ℹ️ Une section **À propos**
* ⚡ Une section présentant les **avantages de Computer Store**
* 💻 Une section de présentation des **produits**
* 🏷️ Des cartes produits avec prix et badges
* 📩 Un formulaire de contact
* 📞 Des informations de contact
* 🦶 Un footer complet avec navigation et coordonnées

---

# 🎯 Objectifs du projet

Ce projet a été réalisé afin de mettre en pratique différentes compétences en développement web.

Les principaux objectifs sont :

* Créer une interface moderne et professionnelle
* Améliorer l'expérience utilisateur
* Organiser correctement une page HTML
* Utiliser des balises HTML sémantiques
* Créer une mise en page responsive
* Utiliser Flexbox et CSS Grid
* Améliorer l'accessibilité du site
* Organiser proprement le code HTML et CSS
* Préparer le projet pour une évolution future avec JavaScript

L'objectif principal est de créer un site :

> **Simple, moderne, responsive et agréable à utiliser.**

---

# 🛠️ Technologies utilisées

| Technologie   | Utilisation                           |
| ------------- | ------------------------------------- |
| HTML5         | Structure du site                     |
| CSS3          | Design et mise en page                |
| Flexbox       | Alignement des éléments               |
| CSS Grid      | Organisation des produits et sections |
| Media Queries | Adaptation aux différents écrans      |
| Variables CSS | Gestion des couleurs                  |
| Git           | Gestion des versions                  |
| GitHub        | Hébergement du code                   |
| GitHub Pages  | Mise en ligne du site                 |

---

# 🧱 Structure du site

Le site est organisé autour de plusieurs sections principales.

```text
HEADER
│
├── Logo
│
└── Navigation
    ├── Accueil
    ├── À propos
    ├── Produits
    └── Contact


MAIN
│
├── 🏠 Accueil / Hero
│
├── ℹ️ À propos
│
├── ⚡ Nos avantages
│
├── 💻 Nos produits
│
└── 📩 Contact


FOOTER
│
├── Présentation de Computer Store
│
├── Navigation
│
├── Informations de contact
│
└── Copyright
```

---

# 🏠 Section Accueil

La page commence par une section **Hero** moderne.

Elle contient :

* un badge de présentation ;
* un titre principal ;
* une description ;
* un bouton vers les produits ;
* un bouton pour découvrir davantage le site ;
* une image représentant un ordinateur.

Exemple :

```text
💻 Votre partenaire informatique

La technologie adaptée
à vos besoins.

[ Découvrir nos produits ]  [ En savoir plus ]
```

Cette section permet à l'utilisateur de comprendre rapidement l'objectif du site dès son arrivée.

---

# ℹ️ Section À propos

La section **À propos** présente Computer Store et son objectif.

Elle explique que le site propose du matériel informatique destiné :

* aux étudiants ;
* aux professionnels ;
* aux passionnés de technologie ;
* aux utilisateurs recherchant du matériel adapté à leurs besoins.

La section contient également un lien permettant d'accéder directement aux produits.

---

# ⚡ Pourquoi choisir Computer Store ?

Une nouvelle section présente les principaux avantages de Computer Store.

Elle met en avant trois éléments :

### ⚡ Performance

Des ordinateurs adaptés aux tâches quotidiennes et aux besoins plus exigeants.

### ✓ Qualité

Une sélection de matériel pensée pour proposer une expérience fiable et agréable.

### 💬 Accompagnement

Une aide permettant aux utilisateurs de mieux choisir le matériel correspondant à leurs besoins.

Cette section améliore l'expérience utilisateur en présentant clairement les points forts du site.

---

# 💻 Section Produits

La section Produits présente différents ordinateurs sous forme de **cartes modernes**.

Chaque carte peut contenir :

* une image ;
* un badge, par exemple **Nouveau** ;
* le nom du produit ;
* une description ;
* le prix ;
* un bouton d'action.

Exemple :

```text
┌────────────────────────────┐
│         NOUVEAU            │
│                            │
│       🖥️ IMAGE PRODUIT      │
│                            │
├────────────────────────────┤
│ Ordinateur portable        │
│                            │
│ Description du produit...  │
│                            │
│ 250 000 FCFA               │
│                            │
│      [ Acheter → ]         │
└────────────────────────────┘
```

Les produits sont organisés à l'aide de **CSS Grid** afin de s'adapter automatiquement aux différentes tailles d'écran.

---

# 🎨 Design et approche UI/UX

Le nouveau design du site a été pensé pour être :

* ✨ moderne ;
* 💻 professionnel ;
* 📱 responsive ;
* 🎯 facile à comprendre ;
* 🧭 simple à naviguer ;
* 👀 agréable visuellement.

L'interface utilise notamment :

* des espaces réguliers entre les éléments ;
* des cartes avec coins arrondis ;
* des boutons visuellement distincts ;
* des effets au survol ;
* une hiérarchie claire entre les titres et les textes ;
* des sections bien séparées ;
* des couleurs cohérentes.

L'objectif est d'améliorer à la fois l'apparence du site et l'expérience de l'utilisateur.

---

# 🎨 Identité visuelle

Le site utilise principalement une identité visuelle basée sur des couleurs modernes.

Les variables CSS permettent de centraliser la gestion des couleurs.

Exemple :

```css
:root {
    --orange-principal: #F5A900;
    --vert: #007900;
    --blanc: #FFFFFF;
    --noir: #222222;
    --gris: #F3F3F3;
}
```

### 🟠 Orange

Utilisé pour mettre en avant certains éléments importants de l'interface et renforcer l'identité visuelle du site.

### 🟢 Vert

Utilisé principalement pour les actions importantes, certains boutons et éléments interactifs.

### ⚪ Blanc

Permet de garder une interface claire, propre et facile à lire.

### ⚫ Noir et gris

Utilisés pour les textes, les descriptions et la création d'une bonne hiérarchie visuelle.

---

# 📩 Section Contact

La section Contact permet à l'utilisateur d'envoyer un message.

Le formulaire contient notamment :

* Nom
* Prénom
* Adresse e-mail
* Numéro de téléphone
* Message

Les champs utilisent des balises `label` afin d'améliorer l'accessibilité.

Exemple :

```html
<label for="mail">
    Adresse e-mail
</label>

<input
    type="email"
    id="mail"
    name="mail"
    placeholder="exemple@email.com"
    autocomplete="email"
    required
>
```

Le formulaire propose également deux boutons :

* **Envoyer le message**
* **Effacer**

⚠️ Pour le moment, le formulaire est uniquement présent côté front-end. Les informations ne sont pas encore envoyées vers un serveur.

---

# 🦶 Footer

Le footer a été amélioré afin de fournir davantage d'informations.

Il contient :

### Computer Store

Une courte présentation du site.

### Navigation

Des liens vers les différentes sections :

* Accueil
* À propos
* Produits
* Contact

### Contact

Les informations permettant de contacter Computer Store :

* 📧 Adresse e-mail
* 📞 Numéro de téléphone

Le bas du footer contient également les informations de copyright.

---

# ♿ Accessibilité

Plusieurs bonnes pratiques d'accessibilité sont utilisées dans le projet.

Notamment :

* utilisation de balises HTML sémantiques ;
* utilisation de `alt` pour les images ;
* utilisation de `label` pour les champs du formulaire ;
* utilisation de `aria-label` lorsque nécessaire ;
* utilisation de `aria-hidden="true"` pour certains éléments décoratifs ;
* champs obligatoires avec `required` ;
* utilisation de `autocomplete` pour améliorer le remplissage du formulaire.

Exemple :

```html
<a
    href="#accueil"
    class="logo"
    aria-label="Retour à l'accueil"
>
```

L'attribut `aria-label` permet notamment aux technologies d'assistance de mieux comprendre la fonction du lien.

---

# 📱 Responsive Design

Le site est conçu pour fonctionner sur plusieurs tailles d'écran.

## 🖥️ Ordinateur

Sur les grands écrans :

* les sections utilisent plusieurs colonnes ;
* les produits sont organisés en grille ;
* les éléments sont disposés horizontalement lorsque cela améliore la lisibilité.

## 📱 Tablette

Sur tablette :

* certaines grilles passent à moins de colonnes ;
* les espacements sont adaptés ;
* la navigation reste accessible.

## 📱 Téléphone

Sur téléphone :

* les sections passent progressivement sur une seule colonne ;
* les boutons restent faciles à utiliser ;
* les images s'adaptent à la largeur de l'écran ;
* le contenu reste lisible.

Cette adaptation est réalisée grâce aux **Media Queries CSS**.

---

# 📁 Structure du projet

```text
Computer-Store/
│
├── index.html
│
├── css/
│   └── main.css
│
├── img/
│   ├── logo computeur store.png
│   ├── pc.png
│   ├── ordinateur.png
│   ├── OIP.webp
│   ├── Desktop-Computer-PNG-Free-Download.png
│   ├── 61qN9d08hgL._AC_SL1500_.jpg
│   └── 61rrbeZa4WL._AC_.jpg
│
└── README.md
```

---

# 🧩 Fonctionnalités actuelles

Le site propose actuellement :

* ✅ Navigation entre les différentes sections
* ✅ Défilement fluide
* ✅ Section Hero moderne
* ✅ Présentation de Computer Store
* ✅ Section avantages
* ✅ Présentation des produits
* ✅ Cartes produits
* ✅ Badges sur certains produits
* ✅ Boutons d'action
* ✅ Formulaire de contact
* ✅ Bouton d'envoi
* ✅ Bouton de réinitialisation
* ✅ Liens e-mail et téléphone
* ✅ Design responsive
* ✅ Effets au survol
* ✅ Utilisation de bonnes pratiques d'accessibilité
* ✅ Structure HTML sémantique
* ✅ Mise en ligne possible avec GitHub Pages

---

# ⚠️ Fonctionnalités à développer

Le projet est actuellement principalement un projet **Front-End**.

Certaines fonctionnalités pourraient être ajoutées dans le futur.

Par exemple :

* 🛒 Panier d'achat
* 💳 Système de paiement
* 🔐 Authentification des utilisateurs
* 📦 Gestion des commandes
* 🗄️ Base de données
* 📩 Traitement réel du formulaire
* 🔎 Recherche de produits
* 🏷️ Système de catégories
* ❤️ Liste de favoris
* 🌙 Mode sombre
* ⚡ Ajout de JavaScript
* 🔧 Ajout d'un backend

---

# 🚀 Évolution possible du projet

Le projet peut progressivement évoluer vers une véritable plateforme de vente en ligne.

```text
HTML + CSS
      ↓
Site vitrine
      ↓
Présentation des produits
      ↓
JavaScript
      ↓
Interactivité
      ↓
Panier
      ↓
Backend
      ↓
Base de données
      ↓
Gestion des utilisateurs
      ↓
Commandes
      ↓
Paiement
```

---

# 🔧 Installation en local

## 1. Cloner le projet

```bash
git clone URL_DU_REPOSITORY
```

## 2. Entrer dans le dossier

```bash
cd Computer-Store
```

## 3. Ouvrir le projet

Ouvrez le fichier :

```text
index.html
```

Vous pouvez l'ouvrir avec un navigateur comme :

* Google Chrome
* Microsoft Edge
* Mozilla Firefox

Vous pouvez également utiliser **Visual Studio Code** avec une extension permettant de lancer le projet localement.

---

# 🌐 Mise en ligne avec GitHub Pages

Le projet peut être publié gratuitement avec GitHub Pages.

Les étapes principales sont :

1. Créer un dépôt GitHub.
2. Ajouter le fichier `index.html`.
3. Ajouter les dossiers `css` et `img`.
4. Ajouter le fichier `README.md`.
5. Envoyer les fichiers sur GitHub.
6. Ouvrir les paramètres du dépôt.
7. Aller dans la section **Pages**.
8. Sélectionner la branche principale.
9. Sélectionner le dossier contenant le fichier `index.html`.
10. Enregistrer.

GitHub Pages génère ensuite une version accessible en ligne du site.

---

# 📚 Compétences mises en pratique

## HTML5

Le projet permet de travailler avec :

* la structure d'une page web ;
* les balises sémantiques ;
* les sections ;
* les liens ;
* les images ;
* les formulaires ;
* les attributs `id` et `class` ;
* les attributs `alt` ;
* les attributs `aria-label`.

## CSS3

Le projet permet également de pratiquer :

* les sélecteurs CSS ;
* les variables CSS ;
* les couleurs ;
* les marges ;
* le `padding` ;
* Flexbox ;
* CSS Grid ;
* le Responsive Design ;
* les Media Queries ;
* les transitions ;
* les effets au survol ;
* les bordures arrondies ;
* les ombres ;
* l'organisation d'une interface moderne.

---

# 👨‍💻 Auteur

**Koné Mohamed**

Développeur Web Front-End en formation.

Ce projet a été réalisé dans le cadre de mon apprentissage du développement web afin de mettre en pratique mes connaissances en :

* HTML5
* CSS3
* Responsive Design
* UI/UX
* Accessibilité web
* Organisation d'un projet web

---

# 📄 Licence

Ce projet est réalisé dans un objectif d'apprentissage et de démonstration.

Vous pouvez consulter le code et vous en inspirer pour vos propres projets.

---

# ⭐ Conclusion

**Computer Store** est un projet qui évolue progressivement.

Il représente une étape dans mon apprentissage du développement web et pourra être amélioré avec de nouvelles technologies et fonctionnalités.

> **Computer Store — La technologie adaptée à vos besoins.** 💻🚀
