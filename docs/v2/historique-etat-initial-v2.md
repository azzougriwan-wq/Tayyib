# Audit V2 — état de référence (avant toute modification)

Base : branche `cuisines-pays-tables`, commit `35a2afb` (9 décembre 2026).
Branche de travail : `refonte-qualite-v2`. Les mesures brutes sont dans `reference-lighthouse.json` et `reference-axe.json`.

## Conditions de mesure

- Site généré localement avec `build_web.sh` + `build_seo.py --no-geocode`, à partir de `www/data/restaurants.json` du dépôt (396 adresses ; les commerces et les ajouts manuels géocodés n'y figurent qu'après la mise à jour automatique).
- Lighthouse 12.8.2, profil mobile par défaut (Moto G simulé, réseau 4G lente simulée), Chrome headless.
- Les photos (images.pexels.com) et les tuiles de carte (tile.openstreetmap.org) sont **bloquées** dans l'environnement de mesure : les poids et LCP ci-dessous les excluent. Ce sont des mesures de laboratoire, pas des données réelles d'usage.
- axe-core 4.11, règles WCAG 2.0/2.1/2.2 A et AA, fenêtre 390 × 844.

## Lighthouse mobile (référence)

| Page | Perf. | Access. | Bonnes pratiques | SEO | LCP | CLS | TBT | Poids |
|---|---|---|---|---|---|---|---|---|
| Accueil | 97 | 96 | 96 | 100 | 2,3 s | 0,001 | 10 ms | 372 Ko |
| Carte | 87 | 96 | 96 | 100 | 3,5 s | 0,005 | 30 ms | 457 Ko |
| Fiche restaurant | 99 | 96 | 100 | 100 | 2,0 s | 0,023 | 0 ms | 170 Ko |
| Ville (Paris 11e) | 99 | 95 | 100 | 100 | 1,9 s | 0,031 | 0 ms | 149 Ko |
| On mange quoi ? | 96 | 96 | 100 | 100 | 2,7 s | 0 | 30 ms | 311 Ko |
| Plats | 95 | 96 | 100 | 100 | 2,9 s | 0 | 20 ms | 307 Ko |
| Comparer | 94 | 95 | 100 | 63* | 2,8 s | 0,072 | 40 ms | 306 Ko |
| Transparence | 99 | 95 | 100 | 100 | 1,8 s | 0,024 | 0 ms | 144 Ko |

\* page volontairement non indexée (noindex) : Lighthouse la pénalise, ce n'est pas un défaut.

## axe-core (référence)

| Page | Violations |
|---|---|
| Accueil | 33 (contraste) |
| Carte | 2 (bouton sans nom accessible, zone tactile 22 px) |
| Fiche | 6 (contraste) |
| Paris 11e | 14 (contraste) |
| On mange quoi ? | 1 |
| Budget | 25 |
| Plats (recherche couscous) | 6 |
| Comparer | 1 |
| Alertes | 60 (formulaire grisé à 45 % d'opacité) |
| Transparence | 2 |
| Proposer | 1 |
| Ramadan | 15 |
| Nouveautés | 1 |
| Guides | 4 |

Causes principales : l'or `#a47c3b` sur fond ivoire (3,55:1) ou blanc (3,8:1) pour les surtitres, métadonnées de cartes et le badge « Certification vérifiée » (3,26:1) ; le gris `#7b8883` des valeurs « Non renseigné » (3,68:1).

## SEO (référence)

553 pages HTML, 465 URL dans le sitemap, 88 pages en noindex (fiches pauvres, outils personnels, administration). Toutes les pages ont une description et une balise canonique. 3 titres dupliqués (chaînes homonymes dans la même ville). La page `/carte/` n'a pas de titre `h1`. Open Graph présent sur l'accueil.

## Cartographie

| Fichier | Lignes | Rôle |
|---|---|---|
| scripts/fetch_osm.py | 487 | Overpass → liste, corrections manuelles, statut effectif, familles, offres |
| scripts/build_seo.py | 2 354 | Toutes les pages HTML, sitemap, meta.json, flux RSS, tableau de bord |
| scripts/check_data.py | 146 | Contrôle des données manuelles |
| scripts/changes.py | 99 | Journal hebdomadaire des changements |
| www/app.js | 848 | Carte et liste (Leaflet), filtres, fiche courte, favoris |
| www/tools.js | 753 | On mange quoi ?, budget, plats, comparateur, alertes, favoris, comparaison |
| www/home.js | 193 | Recherche de l'accueil, ouverts maintenant |
| www/hours.js | 138 | Lecture des horaires OpenStreetMap |
| www/i18n.js | 458 | Textes FR/EN de l'appli |
| www/styles.css / pages.css | 392 / 407 | Styles appli / site |

Flux : Overpass + `data/overrides.json` → `fetch_osm.py` → `www/data/restaurants.json` → `build_seo.py` (pages, `meta.json`) → GitHub Pages. Les outils (`tools.js`, `app.js`, `home.js`) relisent `restaurants.json` dans le navigateur.

Tests existants : `npm test` (horaires, outils, statuts, offres, familles, journal, contrôle des données, conversion OSM) — **tous verts**.

## Anomalies vérifiées dans le code

### P0 — fiabilité halal et règles métier
1. « 100 % halal » affiché à partir de `diet:halal=only` d'OpenStreetMap, sans vérification (cartes de résultats, comparateur, passeport, filtre de « On mange quoi ? »).
2. Le passeport déduit « Viande non halal sur place : Non » de cette même étiquette.
3. `fetch_osm.alcohol_of` déduit « alcool servi » de `bar=yes` (un comptoir n'implique pas d'alcool).
4. Le statut « fournisseurs vérifiés » est accepté avec le seul nom d'un fournisseur (`check_data.py`).
5. Le statut « certification vérifiée » n'exige ni preuve documentaire, ni périmètre, ni source.
6. L'expiration (12 mois / certificat échu) n'est calculée qu'à la génération hebdomadaire : entre deux mises à jour, un statut expiré reste affiché.
7. La logique halal est dupliquée dans quatre fichiers (`fetch_osm.py`, `build_seo.py`, `app.js`, `tools.js`) sans source commune.
8. « Surprends-moi » ignore les critères saisis et, sans adresse ouverte, élargit silencieusement à toute la liste.
9. Budget : un seul plat dans la tranche classe le restaurant en « prix vérifié » pour un repas.
10. Familles : un seul équipement suffit à qualifier un lieu « adapté aux familles » (filtre de la carte, ambiance de « On mange quoi ? », sélection « En famille »).
11. `data/plats.json` : associations abusives (samgyeopsal — porc — dans « barbecue coréen », faux-filet assimilé à l'entrecôte, petit-déjeuner au brunch, bagel / wrap / bánh mì au sandwich, `cuisine=breakfast` → brunch, `cuisine=chicken` → poulet frit, `grill` → grillades).

### P1
1. Contrastes insuffisants (or et gris) : 170 violations axe sur 15 pages.
2. Carte : bouton Filtres sans nom accessible ; zone tactile de 22 px.
3. Mobile : la navigation se réduit à la cloche « Alertes » ; aucun accès direct aux outils hors accueil et pied de page.
4. Comparateur : compare des chaînes HTML, pas de mode « différences seulement », 4 colonnes serrées sur mobile, pas de partage.
5. Recherche : l'accueil ne comprend ni lieu + plat, ni budget, ni critères (« sans alcool », « ce soir », « pour six »).
6. Budget : aucune validation (bornes négatives, minimum > maximum, convives invalides).

### P2
1. 3 titres de pages dupliqués ; `/carte/` sans `h1`.
2. Carte : LCP 3,5 s (Leaflet et données chargés d'emblée).
3. Ramadan : dates prévisionnelles et officielles non distinguées par un champ.
4. Alertes : l'option « notification du navigateur » peut laisser croire à des notifications en arrière-plan.

### P3
1. Fonctions de libellés en double entre `build_seo.py` et `tools.js` (niveaux, cuisines).
2. Pas de test du parcours navigateur dans `npm test`.

## Grille de notation de départ (sur 10, argumentée)

| Axe | Note | Justification |
|---|---|---|
| Concept et différenciation | 7,5 | Transparence halal sourcée unique ; mais promesses « 100 % halal » non tenues |
| Richesse fonctionnelle | 7 | 8 outils réels ; parcours dispersés, pas de favoris complets ni de recherche universelle |
| Architecture technique | 7 | Statique, simple, automatisée ; logique métier dupliquée |
| UX/UI | 6,5 | Élégant sur ordinateur ; navigation mobile quasi absente, outils éparpillés |
| Accessibilité | 6 | 170 violations de contraste, bouton sans nom |
| Performance | 8,5 | Lighthouse 87–99 ; carte à 3,5 s de LCP |
| SEO | 8 | Pages, sitemap et JSON-LD propres ; doublons mineurs |
| Sécurité et RGPD | 7,5 | Pas de données personnelles collectées ; échappement à vérifier partout |
| Qualité du code | 6,5 | Tests présents ; fichiers longs, logique dupliquée |
| Fiabilité des données | 5,5 | Onze écarts P0 aux règles métier |
