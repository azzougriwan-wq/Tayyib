# Tayyib — restaurants halal à Paris et en petite couronne

Site web + appli Android qui recensent les restaurants halal de Paris (75), des Hauts-de-Seine (92), de Seine-Saint-Denis (93) et du Val-de-Marne (94).

- **Carte et liste**, recherche, tri par nom, par distance ou « ouverts d’abord »
- **Filtres** : type de cuisine, prix par personne, horaires et « ouvert maintenant », terrasse, vente à emporter, livraison, réservation, accès fauteuil roulant, alcool, niveau halal (certifié / déclaré / non vérifié), département
- **Autour de moi**, favoris, partage d’une fiche, mode sombre, français / anglais, fonctionne hors connexion
- **Dons PayPal** intégrés, emplacements publicitaires prêts (désactivés)
- **Mise à jour automatique chaque lundi** à partir d’OpenStreetMap, sans serveur à payer

Tout tourne gratuitement sur GitHub : GitHub Pages héberge le site, GitHub Actions met la liste à jour et fabrique l’APK.

---

## 1. Mise en ligne (une seule fois, environ 15 minutes)

1. **Créer le dépôt** : sur github.com, bouton **New repository**, nom `tayyib`, visibilité **Public** (obligatoire pour GitHub Pages gratuit), sans README.
2. **Envoyer les fichiers** de ce dossier dans le dépôt (bouton **Add file > Upload files**, ou `git push`).
3. **Activer le site** : **Settings > Pages > Build and deployment > Source : GitHub Actions**.
4. **Clé de signature de l’APK** : **Settings > Secrets and variables > Actions > New repository secret**, deux fois :
   - Name `ANDROID_KEYSTORE_B64`, Secret : tout le contenu du fichier `ANDROID_KEYSTORE_B64.txt` fourni à part ;
   - Name `ANDROID_KEYSTORE_PASSWORD`, Secret : le mot de passe fourni à part.

   Garde ces deux éléments précieusement et hors du dépôt : ils signent toutes les futures versions de l’appli.
5. **Lancer la première publication** : onglet **Actions**, choisir **Site et liste des restaurants**, puis **Run workflow**. Recommencer avec **Appli Android (APK)**.

Après quelques minutes :

| Quoi | Adresse |
|---|---|
| Site | `https://<ton-compte>.github.io/tayyib/` |
| APK Android | `https://github.com/<ton-compte>/tayyib/releases/download/android/tayyib.apk` |

Ces adresses sont remplies automatiquement dans l’appli, il n’y a rien à modifier.

**Installer l’APK** : ouvrir le lien sur le téléphone Android, télécharger, puis autoriser l’installation depuis le navigateur quand Android le demande.

## 2. Recevoir des dons (PayPal)

1. Créer un lien **PayPal.Me** sur paypal.me (ou un bouton « Faire un don » depuis ton compte PayPal).
2. Ouvrir `www/config.js` sur GitHub (icône crayon), coller le lien dans `paypalDonateUrl`, puis **Commit changes**.

Le bouton apparaît alors dans le menu et dans un encart en haut de la liste (que chaque visiteur peut masquer). Les dons arrivent sur ton compte PayPal, que tu vires ensuite sur ton compte bancaire.

À renseigner au même endroit :
- `contactEmail` : adresse de contact (de préférence une adresse dédiée, elle est publique) ;
- `suggestFormUrl` : lien d’un Google Form « Proposer un restaurant / signaler une erreur ». Sans formulaire, l’appli affiche l’adresse de contact.

## 3. Corriger ou ajouter un restaurant

Deux façons :

- **Sur OpenStreetMap** (recommandé) : chaque fiche de l’appli a un lien « Corriger sur OpenStreetMap ». La correction profite à tout le monde et apparaît dans Tayyib au lundi suivant.
- **Dans `data/overrides.json`**, pour une correction propre à Tayyib (identifiant visible dans l’adresse de la fiche, ex. `#r-n123456`) :

```json
{
  "remove": ["n123456"],
  "edit": {
    "n654321": { "halal": "declare", "src": "https://site-du-restaurant.fr", "srcName": "site du restaurant", "price": "15-30" }
  },
  "add": [
    { "id": "x-1", "name": "Nom du restaurant", "lat": 48.8841, "lon": 2.3712, "dep": "75",
      "addr": "12 rue Exemple", "cp": "75019", "city": "Paris", "cuisines": ["turque"],
      "price": "lt15", "oh": "Mo-Su 11:00-23:00", "terrace": true, "takeaway": true, "halal": "declare" }
  ]
}
```

Valeurs possibles :
- `halal` (statut de transparence) : `certification` (certificat vu par Tayyib : `certBody` et `verifie` obligatoires), `fournisseurs` (justificatifs vus : `verifie` et `passport.supplier` ou `passport.docs`), `declare` (le restaurateur l’affirme, avec `src`), `partiel` (avec `partielNote`), `non_verifie`, `contradictoire` (vérification en cours). Un statut vérifié repasse en « non vérifié » après 12 mois ou à l’échéance du certificat.
- `price` : `lt15` (moins de 15 €), `15-30`, `gt30` (plus de 30 €) — fourchette **estimée**
- `cuisines` : voir la liste dans `scripts/build_seo.py` (CUISINES), ex. `marocaine`, `libanaise`, `indienne`, `francaise`, `pizza`, `kebab`, `burger`, `poulet`…
- `oh` : horaires au format OpenStreetMap, ex. `Mo-Fr 11:30-14:30,18:30-23:00; Sa,Su 12:00-00:00`

Champs de la fiche complète (tous facultatifs). Chaque valeur peut être simple, ou détaillée avec sa source :
`{"v": valeur, "by": "tayyib" | "restaurateur" | "communaute", "src": "lien", "date": "AAAA-MM-JJ"}`.

```json
"n654321": {
  "halal": "certification", "certBody": "Nom de l'organisme", "verifie": "2026-12-01",
  "passport": { "certUntil": "2027-06-30", "supplier": {"v": "Nom du fournisseur", "by": "restaurateur"},
                "docs": ["certificat"], "perimetre": "integral", "nonHalalMeat": false, "alcohol": false,
                "alcoolCuisine": false, "preparation": "Cuisine séparée" },
  "family": { "chaiseHaute": true, "menuEnfant": {"v": true, "by": "communaute", "date": "2026-12-05"},
              "poussette": true, "tableLanger": false, "jeux": false, "grandesTables": true,
              "parking": "Parking public à 100 m", "groupes": true, "calme": "calme" },
  "dishes": [ {"name": "Couscous royal", "price": 18}, {"name": "Entrecôte frites", "price": 24} ],
  "menuDate": "2026-12-01", "menuSrc": "https://lien-de-la-carte",
  "prixMoyen": {"v": 22, "by": "tayyib", "date": "2026-12-01"},
  "offers": [ {"type": "iftar", "title": "Menu iftar", "price": 25, "from": "2027-02-08", "to": "2027-03-09",
               "src": "https://instagram.com/…", "by": "restaurateur"} ],
  "ohRamadan": "Tous les jours 17:30-02:00"
}
```
- `offers.type` : `iftar`, `suhoor`, `buffet`, `promo`, `menu`, `evenement`. Une offre disparaît d’elle-même après sa date de fin.
- `calme` : `calme`, `modere`, `anime`.
- Avant chaque publication, `scripts/check_data.py` contrôle ces champs : en cas d’erreur, le message dans l’onglet **Actions** dit quoi corriger.

Les modifications sont prises en compte à la prochaine publication (relancer **Site et liste des restaurants** pour ne pas attendre lundi).

## 4. Être trouvé sur Google (SEO)

L’appli est une seule page en JavaScript : Google n’y voit presque rien. À chaque publication, `scripts/build_seo.py` ajoute donc des pages HTML classiques, lisibles par Google :

| Page | Exemple d’adresse |
|---|---|
| Une par restaurant | `restaurant/azaytoona-paris-18e/` |
| Une par ville ou arrondissement (2 restaurants ou plus) | `halal/paris-11e/`, `halal/montreuil/` |
| Une par type de cuisine | `halal/kebab/`, `halal/burger/` |
| Cuisine dans une ville (3 restaurants ou plus) | `halal/paris-18e/poulet/` |
| Département et sommaire | `halal/seine-saint-denis/`, `halal/` |
| Sélections (ouverts après minuit, 100 % halal, dimanche, terrasse, livraison) | `selection/ouverts-tard/` |

Sur le site, la page d’accueil est une vitrine (recherche « Quoi ? Où ? », restaurants ouverts maintenant, cuisines en photos, sélections, quartiers) et la carte passe à l’adresse `carte/`. L’APK garde la carte en page d’accueil. Les photos d’illustration viennent de Pexels (licence libre) et se changent dans `data/photos.json`.

S’y ajoutent `sitemap.xml` (la liste des pages pour Google), `robots.txt`, une page `404.html` et les données structurées schema.org (Restaurant, horaires, fil d’Ariane). Les fiches sans adresse, horaires, téléphone ni site web restent consultables mais sont marquées « noindex », pour ne pas présenter à Google des pages presque vides.

Ville et arrondissement manquent pour beaucoup de lieux dans OpenStreetMap. Ils sont retrouvés à partir des coordonnées (Géoplateforme de l’IGN, à défaut geo.api.gouv.fr, gratuits et sans clé) et gardés dans `data/geo_cache.json`, que GitHub met à jour tout seul.

**Déclarer le site à Google (une fois, 10 minutes)**
1. Sur [Google Search Console](https://search.google.com/search-console), **Ajouter une propriété** > **Préfixe de l’URL** > coller l’adresse du site.
2. Choisir la validation **Balise HTML**, copier seulement le code entre les guillemets de `content="…"`.
3. Dans GitHub : **Settings > Secrets and variables > Actions > Variables > New repository variable**, nom `GOOGLE_SITE_VERIFICATION`, valeur : le code. Relancer **Site et liste des restaurants**, puis cliquer **Valider** dans la Search Console.
4. Dans la Search Console, menu **Sitemaps** : ajouter `sitemap.xml`.

Compter plusieurs semaines avant les premières visites venues de Google. Les pages se renforcent avec le temps, les liens d’autres sites (associations, comptes Instagram, forums) et des fiches complètes : chaque correction faite sur OpenStreetMap enrichit aussi la page du restaurant.

**Nom de domaine.** Recommandé pour le référencement et la confiance (et obligatoire pour la pub) : voir ci-dessous. Avec un domaine, la propriété Search Console peut être de type **Domaine** (validation par le fournisseur du domaine).

## 5. Dons, publicité, formulaire, guides

Tout se règle dans `www/config.js` ; tant qu’un réglage est vide, rien ne s’affiche (pas de case vide sur le site) :
- `paypalDonateUrl` : lien PayPal.Me. L’encart « Soutenir Tayyib » apparaît alors sur l’accueil, les fiches et en bas de chaque page.
- `ads.adsenseClient` (`ca-pub-…`) et `ads.listSlot` : emplacements publicitaires sur l’accueil (deux), sur chaque fiche et en bas des pages de liste. Avant d’activer : domaine à soi, validation AdSense, bandeau de consentement RGPD.
- `suggestFormUrl` (lien d’un Google Form) ou `contactEmail` : la page « Proposer un restaurant » envoie vers l’un ou l’autre.

Les guides se trouvent dans `data/guides.json` (blocs de texte, fiches choisies, restaurants autour d’un lieu, offres citées avec leur source). Le bandeau d’événement (ramadan) s’affiche seul entre les dates `from` et `to`. La sélection « Petits prix de la semaine » change chaque lundi.

## 6. Outils du site, alertes, espace Ramadan, administration

**Navigation (V2)** : cinq entrées partout — Accueil, Carte, Découvrir, Favoris, Plus (barre du bas sur mobile). La recherche universelle (`/recherche/`, fichier `www/search.js`) comprend les lieux, plats, cuisines, budgets, moments et critères ; « près de… » utilise le géocodage public de l’IGN. Les règles halal communes sont dans `data/halal-rules.json` (appliquées par `www/halal.js` et `scripts/halal_rules.py`, vérifiées sur les mêmes cas). Mesures et audit : `docs/audit-v2/`.

- **On mange quoi ?** (`/on-mange-quoi/`), **Selon mon budget** (`/budget/`), **Chercher un plat** (`/plats/`), **Comparer** (`/comparer/`), **Alertes** (`/alertes/`) : tout fonctionne dans le navigateur, à partir de la liste publiée. Favoris, comparaison et réglages d’alertes restent sur l’appareil de la personne (aucun compte, aucune donnée personnelle collectée).
- **Recherche par plat** : un plat n’apparaît que s’il est sur la carte (`dishes`), dans les spécialités citées (`plats`) ou dans l’étiquette `cuisine` d’OpenStreetMap. Le dictionnaire des plats et synonymes est dans `data/plats.json`.
- **Prix** : « vérifiés » = `dishes` ou `prixMoyen` (avec date) ; « estimés » = `price`. Les deux sont toujours séparés.
- **Nouveautés et alertes** : chaque lundi, `scripts/changes.py` compare la liste à celle de la semaine précédente et écrit `www/data/changes.json` (nouvelles adresses, statuts halal, certifications, offres, cartes). Page `/nouveautes/`, flux RSS `/nouveautes/feed.xml`, pastille sur « Alertes ». Les alertes par e-mail ou notification push demandent un service externe (voir plus bas).
- **Espace Ramadan** (`/ramadan/`) : réglé dans `data/guides.json`, `events.ramadan` : `active` = `auto` (visible entre `from` et `to`), `on` ou `off` ; `start` et `end` = premier et dernier jour de jeûne. L’heure de rupture du jeûne est calculée (coucher du soleil à Paris).
- **Tableau de bord interne** : `python3 scripts/build_seo.py --dist dist` écrit `build/admin.html`, à ouvrir sur votre ordinateur (chiffres, statuts, fiches à revoir, offres qui se terminent, derniers changements). Il n’est **jamais** publié : le site GitHub Pages est public, même pour une page non référencée.
- **Statistiques** : créer un compte gratuit sur goatcounter.com (sans cookie, donc pas de bandeau de consentement) et mettre le code dans `goatcounterCode` de `config.js`. Les pages vues et l’utilisation des outils y apparaissent. Gratuit pour un usage non commercial ; avec de la publicité, prévoir l’offre payante.

## 7. Plus tard

**Note Google.** Créer une clé « Places API (New) » dans Google Cloud (carte bancaire demandée, quota gratuit puis payant), la restreindre à l’adresse du site, et la coller dans `googlePlacesKey`. Les conditions de Google interdisent de stocker les notes : l’appli les charge à l’ouverture de chaque fiche.

**Publicité sur le site.** Il faut d’abord un nom de domaine à toi (Google AdSense refuse les adresses en `github.io`) :
1. acheter le domaine, créer le fichier `www/CNAME` contenant le domaine (ex. `tayyib.fr`), le déclarer dans **Settings > Pages > Custom domain**, et ajouter la variable `SITE_URL` (**Settings > Secrets and variables > Actions > Variables**) ;
2. demander la validation AdSense, activer le message de consentement RGPD de Google (**Confidentialité et messages**) ;
3. coller l’identifiant `ca-pub-…` et le numéro d’emplacement dans `ads` de `config.js`, puis mettre à jour `confidentialite.html`.

La publicité dans l’APK passe par Google AdMob et demande un module supplémentaire : à prévoir avec la publication sur le Play Store.

**Play Store.** Compte développeur Google (25 $, une fois). L’APK est déjà signé avec une clé stable, gardée dans les secrets GitHub.

## 8. Obligations

- **Mentions légales** : compléter les champs surlignés dans `www/mentions-legales.html` (nom de l’éditeur). Dès que l’appli génère des revenus réguliers, ils sont à déclarer (souvent en micro-entreprise) : vérifier auprès de l’Urssaf ou d’un comptable.
- **OpenStreetMap** : la mention « © contributeurs OpenStreetMap » doit rester visible (déjà faite sur la carte, dans le menu et les fiches). La liste dérivée est diffusée sous licence ODbL.
- **Halal** : l’appli affiche le niveau d’information disponible, pas une certification. Le texte d’avertissement est dans le menu et les mentions légales. Aucun statut ne s’achète : la publicité et les dons n’ont aucun effet sur les statuts ni sur les résultats.

## Organisation des fichiers

```
www/                    Le site et l'appli (HTML, CSS, JS)
  config.js             Réglages : PayPal, contact, formulaire, Google, pub
  data/restaurants.json Liste générée automatiquement (ne pas modifier à la main)
  tools.js              Outils du site : On mange quoi ?, budget, plats, comparateur, alertes, favoris
  data/changes.json     Journal des changements (automatique)
data/overrides.json     Corrections manuelles, passeport halal, familles, cartes, offres
data/plats.json         Dictionnaire de la recherche par plat
data/guides.json        Guides et espace Ramadan
scripts/check_data.py   Contrôle des données avant publication
scripts/changes.py      Journal des changements de la semaine
scripts/fetch_osm.py    Récupération hebdomadaire depuis OpenStreetMap
scripts/build_web.sh    Préparation du site
scripts/build_seo.py    Pages pour Google (restaurants, villes, cuisines, sitemap)
scripts/week.js         Lecture des horaires pour ces pages
data/geo_cache.json     Villes retrouvées à partir des coordonnées (automatique)
scripts/patch_android.py Réglages Android (localisation, Android 15)
resources/              Icônes et écran de démarrage de l'APK
.github/workflows/      Automatisations GitHub (site + APK)
tests/                  Tests des horaires et de la conversion des données
```

Tester en local : `npm test`, puis `SKIP_VENDOR=1 bash scripts/build_web.sh dist`, `python3 scripts/build_seo.py --dist dist` et ouvrir `dist/` avec un petit serveur web.


## Qualité V2 : tests, contrôles, publication

Documents : `docs/v2/` — `AUDIT_INITIAL.md`, `AUDIT_FINAL.md`, `CHANGELOG_V2.md`, `TEST_REPORT.md`, `PERFORMANCE_REPORT.md`, `RELEASE_CHECKLIST.md`.

| Commande | Rôle |
|---|---|
| `npm test` | Tests unitaires (horaires, règles halal JS et Python, recherche, outils, données, garde-fous OpenStreetMap, coucher du soleil) |
| `python3 scripts/check_data.py` | Contrôle des corrections manuelles (`data/overrides.json`) |
| `python3 scripts/check_site.py dist` | Contrôle du site généré : liens, sitemap, JSON-LD, pages internes, secrets, services tiers, budgets de poids, mentions légales |
| `bash tests/e2e/build.sh /tmp/e2e` puis `E2E_DIST=/tmp/e2e python3 -m pytest tests/e2e` | Tests de bout en bout Playwright, 7 largeurs d'écran |
| `python3 scripts/fetch_osm.py --refresh --out www/data/restaurants.json` | Passage léger, sans OpenStreetMap |

Mise à jour automatique : chaque jour (complète le lundi, légère sinon). Une liste vide ou en chute de plus de 20 % n'est jamais écrite ; le site n'est alors pas republié. Avant toute publication, suivre `docs/v2/RELEASE_CHECKLIST.md`.
