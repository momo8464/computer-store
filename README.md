# 💻 COMPUTER STORE

Bienvenue sur **Computer Store**, un site web de présentation et de vente de matériel informatique.

Le projet a été réalisé avec **HTML5 et CSS3**, avec une attention particulière portée à la structure du code, au design responsive et à l'accessibilité.

---

## 📌 Présentation du projet

**Computer Store** est un site web permettant de présenter différents produits informatiques tels que des ordinateurs portables et des ordinateurs de bureau.

Le site contient plusieurs sections :

* 🏠 **Accueil** — présentation générale du site
* ℹ️ **À propos** — présentation de Computer Store
* 💻 **Produits** — présentation des différents ordinateurs
* 📩 **Contact** — formulaire permettant à l'utilisateur de saisir ses coordonnées
* 📞 **Footer** — informations de contact

---

## 🎯 Objectifs du projet

Ce projet a été réalisé afin de mettre en pratique les connaissances acquises en :

* HTML5
* CSS3
* Flexbox
* CSS Grid
* Responsive Design
* Accessibilité HTML
* Organisation d'un projet web
* Hébergement avec GitHub Pages

L'objectif principal est de créer un site **simple, propre, responsive et facilement compréhensible**.

---

## 🛠️ Technologies utilisées

| Technologie   | Utilisation               |
| ------------- | ------------------------- |
| HTML5         | Structure du site         |
| CSS3          | Design et mise en page    |
| Flexbox       | Alignement des éléments   |
| CSS Grid      | Organisation des produits |
| Media Queries | Adaptation aux écrans     |
| Git           | Gestion des versions      |
| GitHub        | Hébergement du projet     |
| GitHub Pages  | Mise en ligne du site     |

---

## 📁 Structure du projet

```text
Computer-Store/
│
├── index.html
│
├── css/
│   └── main.css
│
├── img/
│   ├── pc.png
│   ├── ordinateur.png
│   ├── OIP.webp
│   ├── Desktop-Computer-PNG-Free-Download.png
│   ├── 61qN9d08hgL._AC_SL1500_.jpg
│   └── 61rrbeZa4WL._AC_.jpg
|   |__logo computeur store.png
│
└── README.md
```

---

## 🎨 Identité visuelle

Le site utilise principalement quatre couleurs.

### 🟠 Orange

L'orange représente la couleur principale de l'identité visuelle du site.

```css
--orange-principal: #F5A900;
```

Il est principalement utilisé pour le **header** et certains éléments visuels.

### 🟢 Vert

Le vert représente les actions importantes du site.

```css
--vert: #007900;
```

Il est notamment utilisé pour :

* les boutons ;
* les prix ;
* certains titres ;
* les actions principales.

### ⚪ Blanc

Le blanc permet de garder une interface propre et lisible.

```css
--blanc: #FFFFFF;
```

Il est notamment utilisé pour :

* le fond principal ;
* les cartes produits ;
* les champs du formulaire.

### 🩶 Gris clair

Le gris clair permet de différencier certaines sections.

```css
--gris: #F3F3F3;
```

Il est notamment utilisé pour la section contact et certains arrière-plans.

---

## 📱 Responsive Design

Le site est conçu pour fonctionner sur différentes tailles d'écran.

### 🖥️ Ordinateur

Sur un écran large, les produits sont affichés sur **3 colonnes**.

```text
┌──────────┐ ┌──────────┐ ┌──────────┐
│ Produit  │ │ Produit  │ │ Produit  │
└──────────┘ └──────────┘ └──────────┘
```

### 📱 Tablette

Sur une tablette, les produits passent à **2 colonnes**.

```text
┌──────────┐ ┌──────────┐
│ Produit  │ │ Produit  │
└──────────┘ └──────────┘

┌──────────┐ ┌──────────┐
│ Produit  │ │ Produit  │
└──────────┘ └──────────┘
```

### 📱 Téléphone

Sur un petit écran, les produits sont affichés sur **une seule colonne**.

```text
┌──────────┐
│ Produit  │
└──────────┘

┌──────────┐
│ Produit  │
└──────────┘
```

Cette adaptation est réalisée grâce aux **Media Queries CSS**.

---

## ♿ Accessibilité

Le projet utilise plusieurs bonnes pratiques d'accessibilité.

Par exemple :

* utilisation de balises HTML sémantiques ;
* utilisation de `alt` pour les images ;
* utilisation de `label` pour les champs du formulaire ;
* utilisation de `aria-label` lorsque cela est pertinent ;
* navigation possible au clavier ;
* utilisation de `:focus-visible`.

Exemple :

```html
<label for="mail">Email</label>

<input
    type="email"
    id="mail"
    name="mail"
    required
>
```

Le `for="mail"` du `<label>` correspond au `id="mail"` du champ.

---

## 🧱 Structure HTML

Le site est organisé avec plusieurs balises sémantiques :

```html
<header>
    <!-- Logo et navigation -->
</header>

<main>

    <section id="accueil">
        <!-- Accueil -->
    </section>

    <section id="apropos">
        <!-- À propos -->
    </section>

    <section id="produit">
        <!-- Produits -->
    </section>

    <section id="contact">
        <!-- Contact -->
    </section>

</main>

<footer>
    <!-- Pied de page -->
</footer>
```

Cette organisation permet de rendre le code plus clair et plus facile à maintenir.

---

## 🎨 Organisation du CSS

Le fichier CSS est organisé en plusieurs parties :

```text
1. Reset
2. Variables CSS
3. Styles généraux
4. Header
5. Navigation
6. Contenu principal
7. Accueil
8. À propos
9. Produits
10. Cartes produits
11. Boutons
12. Formulaire
13. Footer
14. Responsive tablette
15. Responsive téléphone
```

Des commentaires sont présents dans le CSS afin de faciliter la compréhension du code.

---

## 🧩 Fonctionnalités actuelles

Le site propose actuellement :

* ✅ Navigation entre les sections
* ✅ Défilement fluide
* ✅ Présentation des produits
* ✅ Cartes produits
* ✅ Boutons d'achat
* ✅ Formulaire de contact
* ✅ Bouton d'envoi
* ✅ Bouton de réinitialisation du formulaire
* ✅ Liens e-mail et téléphone
* ✅ Design responsive
* ✅ Effets au survol
* ✅ Navigation adaptée au clavier
* ✅ Hébergement avec GitHub Pages

---

## ⚠️ Fonctionnalités à développer

Le projet est actuellement principalement **front-end**.

Les boutons **Acheter** sont pour le moment visuels et ne permettent pas encore de réaliser une véritable commande.

Les prochaines évolutions pourraient être :

* 🛒 panier d'achat ;
* 💳 système de paiement ;
* 🔐 authentification des utilisateurs ;
* 📦 gestion des commandes ;
* 🗄️ base de données ;
* 📩 traitement réel du formulaire ;
* 🔎 recherche de produits ;
* 🏷️ système de catégories ;
* 📊 espace administrateur ;
* 🌙 mode sombre ;
* ⚡ ajout de JavaScript.

---

## 🚀 Mise en ligne

Le projet est hébergé avec **GitHub Pages**.

Pour publier un site HTML/CSS avec GitHub Pages :

1. Créer un dépôt GitHub.
2. Ajouter `index.html`.
3. Ajouter les dossiers `css` et `img`.
4. Envoyer les fichiers sur GitHub.
5. Ouvrir les paramètres du dépôt.
6. Accéder à **Pages**.
7. Sélectionner la branche utilisée pour la publication.
8. Enregistrer.
9. Attendre la génération du site.

Le fichier `index.html` constitue la page d'entrée du site.

---

## 🔧 Installation en local

Pour utiliser le projet sur un ordinateur :

### 1. Cloner le projet

```bash
git clone URL_DU_REPOSITORY
```

### 2. Entrer dans le dossier

```bash
cd Computer-Store
```

### 3. Ouvrir le projet

Ouvrir le fichier :

```text
index.html
```

avec un navigateur comme :

* Google Chrome
* Microsoft Edge
* Mozilla Firefox

---

## 📚 Ce que ce projet permet d'apprendre

Ce projet constitue un bon exercice pour apprendre les bases du développement web.

Il permet notamment de comprendre :

### HTML

* structure d'une page web ;
* balises sémantiques ;
* liens ;
* images ;
* formulaires ;
* attributs `id` et `class` ;
* attributs `alt` et `aria-label`.

### CSS

* sélecteurs ;
* variables CSS ;
* couleurs ;
* marges ;
* padding ;
* Flexbox ;
* Grid ;
* responsive design ;
* Media Queries ;
* transitions ;
* `position: sticky` ;
* `z-index` ;
* `object-fit`.

---

## 📈 Évolution du projet

Le projet peut évoluer progressivement d'un simple site statique vers une véritable boutique en ligne.

### Version actuelle

```text
HTML + CSS
      ↓
Site vitrine
      ↓
Présentation des produits
      ↓
Formulaire de contact
```

### Évolution possible

```text
HTML + CSS
      ↓
JavaScript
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

## 👨‍💻 Auteur

**Koné Mohamed**

Projet réalisé dans le cadre de l'apprentissage du développement web.

---

## 📄 Licence

Ce projet est un projet d'apprentissage.

Vous pouvez consulter le code et vous en inspirer pour vos propres projets.

---

## ⭐ Remerciements

Merci à toutes les ressources et outils qui permettent d'apprendre et de progresser dans le développement web.

**Computer Store — Apprendre, créer et progresser.** 🚀
