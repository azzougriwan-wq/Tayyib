# Audit V2 — rapport après intervention

Branche `refonte-qualite-v2` (à partir de `cuisines-pays-tables`, commit `35a2afb`). Rien n'est fusionné.
État de référence : `00-etat-initial.md`. Mesures brutes : `reference-*.json` (avant) et `apres-*.json` (après).

## Conditions de mesure (identiques avant et après)

Site généré localement à partir du même `www/data/restaurants.json` ; Lighthouse 12.8.2 profil mobile (4G lente simulée) ; axe-core 4.11 (WCAG 2.0 à 2.2 A et AA) ; Chrome headless. Les photos Pexels et les tuiles OpenStreetMap sont bloquées dans l'environnement de mesure : la carte a donc aussi été mesurée avec des tuiles servies localement. **Ce sont des mesures de laboratoire** : les données réelles d'usage (Core Web Vitals de terrain) n'existeront qu'après mise en ligne, dans la Search Console.

## Lighthouse mobile : avant → après

| Page | Performance | Accessibilité | Bonnes pratiques | SEO | LCP | CLS |
|---|---|---|---|---|---|---|
| Accueil | 97 → **99** | 96 → **100** | 96 → 96* | 100 → 100 | 2,3 → **2,1 s** | 0,001 → 0,002 |
| Fiche restaurant | 99 → 98 | 96 → **100** | 100 → 100 | 100 → 100 | 2,0 → 2,1 s | 0,023 → 0,022 |
| Ville (Paris 11e) | 99 → 99 | 95 → **100** | 100 → 100 | 100 → 100 | 1,9 → 2,0 s | 0,031 → 0,031 |
| On mange quoi ? | 96 → 94 | 96 → **100** | 100 → 100 | 100 → 100 | 2,7 → 2,9 s | 0 → 0 |
| Plats | 95 → 95 | 96 → **100** | 100 → 100 | 100 → 100 | 2,9 → 2,8 s | 0 → 0 |
| Comparer | 94 → 91 | 95 → **100** | 100 → 100 | 63** → 63** | 2,8 → 2,9 s | 0,072 → 0,089 |
| Transparence | 99 → 99 | 95 → **100** | 100 → 100 | 100 → 100 | 1,8 → 2,0 s | 0,024 → 0,024 |
| Recherche (nouvelle) | — → 92 | — → 98→100*** | — → 100 | — → 63** | — → 3,0 s | — → 0 |
| Découvrir (nouvelle) | — → 93 | — → 100 | — → 100 | — → 100 | — → 3,1 s | — → 0 |
| Carte (tuiles locales) | 87**** → **81 à 85** | 96 → 96 | 96 → 96* | 100 → 100 | — → 3,9 à 4,1 s | 0,005 → 0,005 |

\* l'écart à 100 vient des images Pexels bloquées dans l'environnement de mesure (erreurs réseau dans la console).
\*\* pages volontairement non indexées (recherche personnelle, comparaison) : Lighthouse les pénalise, ce n'est pas un défaut.
\*\*\* le seul point relevé (ordre des titres des résultats) est corrigé dans le dernier commit.
\*\*\*\* mesure de référence faite avec les tuiles bloquées : l'élément le plus grand n'était pas la carte, la comparaison n'est donc pas équivalente.

**Objectif non atteint : la carte** reste sous 90 en performance mobile simulée. L'élément le plus lent est la première tuile du fond de carte, qui dépend de Leaflet (150 Ko) puis du serveur de tuiles. Ce qui a été fait : Leaflet chargé en parallèle des données et préchargé, scripts minifiés (`MINIFY=1`), carte dessinée avant l'arrivée des données. Piste suivante, mesurable après mise en ligne : un fond de carte vectoriel léger ou une image d'aperçu statique en attendant les tuiles.

Poids des scripts du site après minification (esbuild, en publication seulement) : tools.js 76 → 52 Ko, search.js 30 → 21 Ko, app.js 54 → 36 Ko (avant compression gzip de GitHub Pages).

## axe-core : avant → après

| | Avant | Après |
|---|---|---|
| Violations, 15 pages de référence | 170 | **0** hors carte |
| Nouvelles pages (Découvrir, Favoris, Plus, Réglages, Recherche, Tout halal) | — | **0** |
| Carte | 2 | 1 à 3 « zone tactile » : marqueurs qui se chevauchent au zoom courant |

Les marqueurs qui se chevauchent relèvent de l'exception « équivalent » du critère 2.5.8 : chaque adresse est accessible par la liste, synchronisée avec la carte, avec des cibles de 44 px.

Contrôles manuels faits : premier Tab = lien d'évitement ; focus visible partout (contour de 3 px) ; aucune page ne déborde à 320 px de large (18 pages vérifiées, équivalent du zoom à 400 %) ; `prefers-reduced-motion` respecté ; statuts halal lisibles sans la couleur (symbole ✓ ≈ ½ ? ! devant chaque libellé, masqué des lecteurs d'écran) ; autocomplétion au clavier (flèches, Entrée, Échap) selon le motif « combobox » ; résultats annoncés par `aria-live`. **Non fait** : test avec un lecteur d'écran réel (NVDA, VoiceOver) et audit RGAA complet par un tiers.

## SEO : avant → après

| | Avant | Après |
|---|---|---|
| Pages générées | 553 | 558 |
| Titres dupliqués | 3 | **0** |
| Pages sans `h1` | 1 (carte) | **0** |
| Pages indexées dans le sitemap | 465 | 467 (Découvrir, Plus en plus) |
| Pages techniques en noindex | recherche, favoris, réglages, comparateur, administration, anciennes alertes | idem |

Pages par plat : générées seulement si le plat est identifié dans une source chez au moins 3 adresses et n'a pas déjà sa page de cuisine (aucune avec les données actuelles : pas de doublon avec les pages « Couscous & tajine », « Burgers »…). Elles apparaîtront d'elles-mêmes quand les cartes des restaurants seront saisies.

## Anomalies de l'état initial : statut

| Réf. | Anomalie | Statut | Preuve |
|---|---|---|---|
| P0-1 | « 100 % halal » tiré d'OpenStreetMap | Corrigé | « Tout halal » seulement vérifié ou déclaré ; OSM affiché comme communautaire — `tests/halal_cases.json` |
| P0-2 | « Pas de viande non halal » déduit | Corrigé | passeport : « Non renseigné » sans donnée |
| P0-3 | Alcool déduit de `bar=yes` | Corrigé | `tests/test_data.py` |
| P0-4 | Fournisseurs vérifiés sur un simple nom | Corrigé | `halal_cases.json` (« fournisseurs avec le seul nom ») |
| P0-5 | Certification sans preuve, périmètre, source | Corrigé | `data/halal-rules.json`, `check_data.py` |
| P0-6 | Expiration seulement à la génération | Corrigé | `TayyibHalal.current`, badge `data-halal-expires` ; testé en avançant l'horloge du navigateur |
| P0-7 | Logique halal dupliquée | Corrigé | une source (`halal-rules.json`), deux implémentations testées sur les mêmes cas |
| P0-8 | « Surprends-moi » élargit en silence | Corrigé | contraintes gardées, critères à assouplir proposés |
| P0-9 | Un plat = un repas dans le budget | Corrigé | quatre natures de prix séparées — `tests/test_tools.js` |
| P0-10 | Un équipement = « adapté aux familles » | Corrigé | dix critères filtrables séparément |
| P0-11 | Associations abusives dans plats.json | Corrigé | synonymes / déclinaisons / plats proches ; samgyeopsal, faux-filet, petit-déjeuner, `breakfast`, `chicken`, `grill` retirés |
| P1-1 | Contrastes | Corrigé | 0 violation axe hors carte |
| P1-2 | Bouton Filtres sans nom, cibles 22 px | Corrigé | marqueurs 26 px, libellé conservé pour les lecteurs d'écran |
| P1-3 | Pas de navigation mobile | Corrigé | barre du bas à 5 entrées, carte comprise |
| P1-4 | Comparateur sur du HTML | Corrigé | valeurs normalisées, différences, partage |
| P1-5 | Recherche limitée | Corrigé | `www/search.js`, `tests/test_search.js` (les 7 exemples du cahier des charges) |
| P1-6 | Budget sans contrôle de saisie | Corrigé | `parseBudget`, `parseGuests` testés |
| P2-1 | Titres dupliqués, carte sans h1 | Corrigé | contrôle SEO ci-dessus |
| P2-2 | LCP de la carte | Partiel | voir « objectif non atteint » |
| P2-3 | Dates du Ramadan | Corrigé | champ `datesStatus` (prévisionnelles / officielles) |
| P2-4 | Promesse de notifications | Corrigé | option retirée ; « Mes nouveautés » explique le fonctionnement local |
| P3-1 | Libellés en double | Partiel | statuts centralisés ; libellés des cuisines encore définis côté Python et côté appli |
| P3-2 | Pas de test du parcours navigateur | Partiel | parcours testés pendant l'audit (Playwright), pas encore dans `npm test` |

## Grille de notation (sur 10)

Notes argumentées, à confirmer par un regard extérieur : l'équipe qui corrige n'est pas la mieux placée pour se noter.

| Axe | Avant | Après | Ce qui empêche d'aller plus haut |
|---|---|---|---|
| Concept et différenciation | 7,5 | 9 | Aucune adresse encore vérifiée sur pièces : la promesse dépend des restaurateurs |
| Richesse fonctionnelle | 7 | 9 | Pas de recherche par carte de restaurant tant que les cartes ne sont pas saisies |
| Architecture technique | 7 | 8,5 | tools.js reste un gros fichier unique (52 Ko minifié) chargé sur toutes les pages |
| UX/UI | 6,5 | 8,5 | À valider avec de vrais utilisateurs sur téléphone ; pas encore de test d'usage |
| Accessibilité | 6 | 9 | Pas de test avec lecteur d'écran réel ni d'audit RGAA externe |
| Performance | 8,5 | 8,5 | Carte à 81–85 en mobile simulé |
| SEO | 8 | 9 | Pages par plat à venir avec les données ; pas encore de données Search Console |
| Sécurité et RGPD | 7,5 | 8,5 | Pas de politique de sécurité du contenu (CSP) possible en en-tête sur GitHub Pages |
| Qualité et maintenabilité | 6,5 | 8,5 | Tests de parcours navigateur hors `npm test` |
| Fiabilité des données et règles métier | 5,5 | 9 | Règles appliquées et testées ; la fiabilité réelle dépend des justificatifs reçus |

**Objectif 9/10 sur chaque axe : non atteint** pour l'architecture, l'UX, la performance, la sécurité et la qualité du code (8,5). Les écarts restants sont listés ci-dessus, avec leur cause.

## Ce qui reste à faire, par ordre d'utilité

1. Après mise en ligne : mesurer les données réelles (Search Console, GoatCounter) et la carte avec les vraies tuiles.
2. Découper `tools.js` (noyau commun + modules par page) si la mesure de terrain le justifie.
3. Ajouter un test de parcours (Playwright) à `npm test` : recherche, favoris, comparateur, carte.
4. Test avec lecteur d'écran et quelques utilisateurs sur téléphone.
5. Saisir les premières cartes et les premiers justificatifs : ils activent le budget vérifié, les pages par plat et les statuts vérifiés.
