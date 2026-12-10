# Journal des modifications — Tayyib V2

Branche `refonte-qualite-v2`, partie de `cuisines-pays-tables` (commit `35a2afb`). Rien n'est fusionné ni publié.

## Étape 2 — objectif 9/10 (commit `8bf3ed8` et suivants)

### Données et règles halal
- **Statut saisi conservé** : une fiche déjà rétrogradée (`halalDeclared`) est réévaluée à chaque passage au lieu d'être figée en « non vérifié » (`www/halal.js`, `scripts/halal_rules.py`, cas commun n° 11 dans `tests/halal_cases.json`).
- **Échéance après génération** : en plus du badge, un avertissement apparaît sur le passeport halal le jour où la vérification expire (`data-expiry-note`, `tools.js`).
- **Prix moyen** : affiché et compté comme « vérifié » seulement s'il est daté et sourcé (`src` ou `by`) ; sinon il est ignoré. `check_data.py` le refuse (`priceOf`, `budgetFit`, `price_info`, tri de la carte).
- **Liens** : site, carte, sources et offres n'acceptent que `http(s)://` avec un domaine (`safe_url` en Python, `safeUrl` en JS) ; `check_data.py` refuse `javascript:`, `data:`, etc.

### Mise à jour depuis OpenStreetMap
- `fetch_osm.py` refuse d'écrire une liste vide ou en chute de plus de 20 % (`--max-drop`) : code de sortie 2, la dernière liste valide reste, le site n'est pas republié.
- Mode `--refresh` : passage quotidien sans OpenStreetMap (échéances halal, offres terminées, corrections manuelles).
- `site.yml` : chaque jour ; complet le lundi, léger les autres jours ; choix manuel possible. Tests (`npm test`) et `check_site.py` avant publication ; droits par tâche (`contents: read` par défaut, `write` seulement pour enregistrer la liste, `pages`/`id-token` seulement pour le déploiement).

### Vie privée, services tiers
- **Consentement** (`www/consent.js`) : AdSense jamais chargé sans « Accepter » ; « Refuser » de même poids ; « Gérer les cookies » en pied de page pour changer d'avis (la page se recharge pour décharger le script). Choix daté, versionné.
- **GoatCounter** : chargé seulement s'il est configuré ; « Ne pas compter mes visites » dans Réglages.
- **Rien n'est appelé si rien n'est configuré** : `consent.js` n'est même pas inclus.
- **Photos d'illustration** copiées dans le site à la génération (`dist/photos/`, cache CI) : le navigateur ne contacte plus Pexels. Sans réseau à la génération, la photo est omise.
- **Tableau de bord interne** : écrit dans `build/admin.html`, plus jamais dans le site publié ; retiré de `robots.txt`.
- Page Confidentialité mise à jour.

### Stockage local
- `www/storage.js` (commun à la carte et au site) : test réel d'écriture, mode temporaire signalé par un bandeau, valeur illisible effacée et signalée, `set()` renvoie `true` seulement si la valeur est enregistrée.
- Plus aucun faux « Ajouté aux favoris » / « Préférences enregistrées » : le message dit « pour cette visite seulement » quand rien n'est conservé.
- Réglages : état de l'enregistrement, option « Ne rien enregistrer sur cet appareil ».

### Géolocalisation
- Recherche « autour de moi » refusée : le critère reste actif et ne laisse rien passer, avec un message et un bouton pour le retirer (avant : tous les résultats, sans filtre de distance).
- Nouveautés « autour de moi » refusées : rien n'est enregistré, la zone précédente est gardée (avant : élargissement à toute la zone).
- Les liens partagés ne contiennent jamais de coordonnées (testé).

### Parcours
- **Contribuer** : le texte complet (tous les champs visibles, avec leurs libellés) est affiché, copiable, puis transmis à la messagerie ou au formulaire externe ; brouillon conservé dans l'onglet ; validation (adresse, lien http(s), dates d'offre) ; mode de transmission expliqué.
- **On mange quoi ?** et **Budget** : l'état du formulaire est dans l'adresse (actualisation, retour arrière, partage).
- **Carte** : filtre alcool en deux niveaux, « sans alcool confirmé » (vérifié ou déclaré) et « toutes sources ».
- **Commerces** : les rubriques boucheries, boulangeries et traiteurs existent toujours ; vides, elles l'expliquent et proposent d'ajouter une adresse (non indexées tant qu'elles sont vides).
- **Barre de navigation mobile** : elle s'affichait en haut de l'écran (en-tête flouté devenu repère de la barre fixe, règle annulée par l'ordre des feuilles de style). Corrigé dans `pages.css`.
- Textes longs sans espace : coupés au lieu de déborder à 320 px.

### Tests et contrôles
- `scripts/check_site.py` : pages internes, liens internes, sitemap, JSON-LD, schémas d'URL, secrets, services tiers inscrits en dur, photos externes, clé Google Places.
- `tests/test_fetch_guards.py`, `tests/test_ramadan.py` (coucher du soleil comparé à une référence indépendante).
- `tests/e2e/` : 33 parcours Playwright × 7 largeurs ; jeu de recette avec charges XSS, prix sans source, certificat échu, horaires après minuit.
- `.github/workflows/tests.yml` : à chaque demande de fusion, tests unitaires, recherche de secrets, recette sur Chromium, Firefox et WebKit. Aucune fusion automatique.

## Étape 1 (commits `cbbf4e4` à `c7b7922`)

Voir `historique-rapport-etape1.md` : règles halal centralisées, six statuts et leurs preuves, « tout halal » et alcool selon la nature de la source, budget en quatre natures de prix, familles critère par critère, synonymes de plats nettoyés, contrastes, navigation à cinq entrées, recherche universelle, favoris et collections, comparateur normalisé, carte allégée, titres uniques.
