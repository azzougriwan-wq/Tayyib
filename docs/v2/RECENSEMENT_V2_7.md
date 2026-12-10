# Tayyib V2.7 — Première campagne documentaire

Date de consultation : 2026-12-10. Base : c22e1c4244113a1b90d413a82d0c8345811d3c31. PR #4 ouverte, pas de fusion ni publication.

## Recette V2.6
[Tests](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48620331619) : toutes les suites unitaires et Chromium/Firefox/WebKit vertes. [Compilation debug Android](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48620331618) réussie. [Lighthouse](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48620331662) : seuil non atteint. Pas de test sur téléphone.

## Méthode de recensement
- Une date de consultation par fiche (`recensementDate`), un lien exact (`src`) et une précision de périmètre (`recensementNote`). La date indique la consultation d'une source, non la date d'émission d'un certificat, ni celle de la dernière collecte OpenStreetMap. Les dates inconnues restent inconnues. Affichage sur fiche web et dans la carte/app. Les dates futures ou sources manquantes sont rejetées dans les corrections.
- Sites de restaurants : déclaration d'un restaurateur ou d'une enseigne, jamais automatiquement certification vérifiée. La mention d'un organisme est une déclaration, tant que le certificat nominatif, son périmètre et sa validité n'ont pas été consultés. Aucun avis client n'établit une certification. Les options halal sans périmètre établi ne suffisent pas à déclarer tout le restaurant halal.
- Les fiches locales et moteurs de recherche servent de pistes de contrôle. Google Maps n'est pas utilisé comme base à copier : les conditions d'utilisation limitent la collecte et la réutilisation de ses contenus dans un annuaire indépendant. Les données persistées dans ce lot viennent de sites officiels ou d'une réponse publique attribuée au restaurateur, pas d'un export Google. Les fiches Google complètes n'ont pas été accessibles directement pour toutes les adresses. Aucun score, avis, prix Google ou donnée Places copiés ; aucun appel Google ajouté au site. Références : https://maps.google.com/help/terms_maps/ et https://cloud.google.com/terms/maps-platform/eea.
- Prix : relevés factuels de la carte officielle, date et URL propres ; mention de la portée de l'échantillon. Pas de prix moyen inventé ; aucune extrapolation d'un menu d'une franchise à une autre. Les prix de FØ Pizza ne sont pas importés car la page contient des indications anciennes.
- Mise à jour des corrections persistantes et de l'instantané versionné pour les identifiants existants, sans nouvelle collecte OSM. Les coordonnées, le nombre et les dates globales OSM sont conservés. Deux corrections d'ajouts manuels existants sont enrichies mais ne sont pas encore présentes dans l'instantané (géocodage/collecte complète nécessaire). Aucune nouvelle adresse ajoutée à l'instantané. Les champs éditoriaux sont explicitement datés.

## Lot enregistré

33 fiches existantes ont reçu une source, une date et un périmètre : 29 déclarations (dont une déjà déclarée) et 4 informations insuffisantes pour relever le statut. Deux ajouts manuels déjà présents dans overrides ont également été documentés, sans prétendre qu'ils sont déjà publiables.

| ID | Restaurant | Statut | Source | Consultation |
|---|---|---|---|---|
| n10002137296 | Chicken street | declare | [Source](https://restaurants.chickenstreet.fr/montfermeil-dame-des-anges/) | 2026-12-10 |
| n10603366997 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/paris-18/) | 2026-12-10 |
| n11862632311 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/paris-19/) | 2026-12-10 |
| n13860645182 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/les-lilas/) | 2026-12-10 |
| n14356228278 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/champigny-sur-marne/) | 2026-12-10 |
| n2191750645 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/kremlin-bicetre/) | 2026-12-10 |
| n3048851406 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/ivry-sur-seine/) | 2026-12-10 |
| n3281892465 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/saint-ouen-avenue-michelet/) | 2026-12-10 |
| n3409192659 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/paris-avenue-clichy/) | 2026-12-10 |
| n3632709393 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/burger-boulogne-billancourt/) | 2026-12-10 |
| n3635439666 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/paris-chatelet/) | 2026-12-10 |
| n5908272637 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/villemomble-gagny/) | 2026-12-10 |
| n8302997749 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/montrouge-malakoff/) | 2026-12-10 |
| n9373875806 | Chicken Street | declare | [Source](https://restaurants.chickenstreet.fr/clichy-jean-jaures/) | 2026-12-10 |
| n9666084617 | Chicken street | declare | [Source](https://restaurants.chickenstreet.fr/burger-noisy-le-sec/) | 2026-12-10 |
| n1180738772 | Quick | declare | [Source](https://www.quick.fr/restaurants/saint-denis-cv) | 2026-12-10 |
| n14140957145 | Quick | declare | [Source](https://www.quick.fr/restaurants/paris-barbes) | 2026-12-10 |
| n2299895366 | Quick | declare | [Source](https://www.quick.fr/restaurants/aulnay-cc) | 2026-12-10 |
| n2301673907 | Quick | declare | [Source](https://www.quick.fr/restaurants/beausevran) | 2026-12-10 |
| n4596867490 | Quick | declare | [Source](https://www.quick.fr/restaurants/la-courneuve-2) | 2026-12-10 |
| n10047018582 | Master Poulet | declare | [Source](https://restaurants.master-poulet.fr/fr/restaurant-poulet-grille/rue-mirabeau-ivry-sur-seine/) | 2026-12-10 |
| n11262965037 | Master Poulet | declare | [Source](https://restaurants.master-poulet.fr/fr/restaurant-poulet-grille/boulevard-maxime-gorki-villejuif/) | 2026-12-10 |
| n13860645178 | Master Poulet Les Lilas | declare | [Source](https://restaurants.master-poulet.fr/fr/restaurant-poulet-grille/bd-de-la-liberte-les-lilas/) | 2026-12-10 |
| n8041219575 | Butcher Square | declare | [Source](https://www.butcher-square.fr/butcher-square-cachan) | 2026-12-10 |
| n14403209819 | Caravana | declare | [Source](https://www.caravana.fr/restaurant-choisy-le-roi-caravana) | 2026-12-10 |
| w1146056471 | O'Tacos | declare | [Source](https://restaurants.o-tacos.com/france/ile-de-france/val-de-marne/alfortville/alfortville-dolet) | 2026-12-10 |
| n6577033200 | Sürpriz - Berliner Kebab | declare | [Source](https://www.surpriz.paris/pages/story) | 2026-12-10 |
| n840870728 | Le Confidentiel | declare | [Source](https://www.restaurantleconfidentiel.fr/) | 2026-12-10 |
| n12788057612 | Casa Rosa | declare | [Source](https://www.thefork.fr/restaurant/casa-rosa-r829797?cc=24751-923) | 2026-12-10 |
| n14125851641 | Noo Wok | non_verifie | [Source](https://noowok93.fr/) | 2026-12-10 |
| n10210974744 | Manal | non_verifie | [Source](https://manalrestaurant.fr/fr) | 2026-12-10 |
| n913551573 | Fø Pizza | non_verifie | [Source](https://fo-pizza.com/paris/) | 2026-12-10 |
| n6655614255 | Yasmin | non_verifie | [Source](https://www.yasminhalalrestoparis.fr/) | 2026-12-10 |
| x-laffame | Ajout manuel à géocoder | declare (non intégré à l'instantané) | [Source](https://laffame-paris.fr/) | 2026-12-10 |
| x-le-jumeyrah | Ajout manuel à géocoder | declare (non intégré à l'instantané) | [Source](https://lejumeyrah.fr/menu/) | 2026-12-10 |

## Prix et autres champs
- Le Confidentiel : 11 plats principaux datés, de 23 à 37 € ; prix à la carte, pas de montant par personne. Source : https://www.restaurantleconfidentiel.fr/menu.
- Casa Rosa : 8 prix sélectionnés, de 13 à 42 €, carte officielle https://casarosa-restaurant.fr/la-carte/. Déclaration halal et sans alcool attribuée à la réponse du restaurant sur TheFork. Aucun justificatif consulté.
- Quick : adresses et équipements explicitement indiqués par les fiches de chaque établissement (jeux, table à langer, parking, PMR quand mentionnés) avec source et date pour chaque champ famille.
- Les autres tarifs et équipements restent inconnus/estimés lorsque non contrôlés. Les menus ne sont pas extrapolés aux chaînes.
- Signalement à traiter : deux identifiants Master Poulet au 12 avenue de Fontainebleau quasi superposés dans la base ; ne pas fusionner automatiquement sans vérification. Fiches dont la situation est incertaine (fermeture, doublon, chaîne avec page inaccessible) à examiner au prochain lot.

## Résultat dans le fichier versionné
396 établissements ; 29 déclarés, 367 non vérifiés ; aucune certification ou justificatif fournisseur nouvellement vérifié. L'objectif de 50 fiches documentées en profondeur n'est pas atteint : 33 fiches avec recensement initial dans l'instantané, 2 avec prix de plats relevés. Un recensement initial ne garantit pas une fiche complète. Continuer par lots, en favorisant aussi les indépendants et les départements 92/93/94 ; ne pas gonfler les chiffres par extrapolation.

## Validation
Test E2E de la date, de la source et de la distinction avec certification ajouté. Tests CI à consulter. Aucun test local du site (clonage indisponible). Aucun appel aux restaurants, aucun certificat nominatif reçu, aucune collecte exhaustive de fiches Google. Ne pas fusionner ni publier.