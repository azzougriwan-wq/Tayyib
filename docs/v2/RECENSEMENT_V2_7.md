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

## Lot 2 — 2026-12-10

Recette lot 1 : [unitaires et trois navigateurs verts](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48623249454), [APK debug compilé](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48623249496), carte sous seuil [Lighthouse](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48623249484).

18 nouvelles fiches ont fait l'objet d'une consultation datée, principalement des indépendants. Une consultation infructueuse pour le halal est documentée comme telle ; elle ne constitue pas un justificatif. Les informations de fiches locales sont utilisées pour recouper, notamment Nouilles Amala, Dely's Naan et L'As du Shawarma. Pas d'import de notes/avis/données Google. Prix relevés sur les menus consultés et distincts du prix moyen d'un repas. Les prix des deux fiches partielles restent dans leur note de périmètre, pas dans la liste des plats recommandables, pour ne pas suggérer les autres plats comme halal.

| ID | Restaurant | Statut | Source | Consultation | Limite |
|---|---|---|---|---|---|
| n12999936951 | Le Pacha | declare | [Source](https://lepachabourget.com/) | 2026-12-10 | Le site propre à cette adresse revendique un établissement entièrement halal et certifié. Aucun document nominatif ni organisme identifiable consulté. |
| n13319505724 | Dely's Naan | declare | [Source](https://delysnaan.fr/) | 2026-12-10 | Le site de l'établissement indique des produits halal ; aucun justificatif ni périmètre exhaustif consulté. L'adresse est recoupée par la fiche locale. |
| n14075014902 | Flat My Burger | declare | [Source](https://www.flatmyburger.fr/restaurant-paris-chatelet) | 2026-12-10 | La page dédiée affirme que toutes les viandes de cette adresse sont halal et annonce une méthode sans électronarcose. Aucun certificat consulté ; autres ingrédients et alcool non établis. |
| n10910986023 | L'As du Shawarma | declare | [Source](https://lasdushawarma.fr/fr) | 2026-12-10 | Le site de l'adresse présente sa cuisine comme halal, et signale aussi des options halal dans le menu. Le périmètre intégral et les justificatifs ne sont pas établis. |
| n14131684435 | Les Saveurs de Babi | declare | [Source](https://lessaveursdebabi.fr/) | 2026-12-10 | Le site signé par l'équipe mentionne halal dans sa présentation ; le périmètre et les justificatifs sont inconnus. La FAQ annonce 12 € en moyenne par plat, et non par repas. |
| n2065214032 | Nouilles Amala | partiel | [Source](https://www.nouillesamala.com/order-online) | 2026-12-10 | La carte de commande présente une marmite de poulet signalée halal et propose également des plats de porc. Périmètre des autres viandes et séparation des préparations non établis. |
| n12747680671 | Piou! Piou! | non_verifie | [Source](https://piou-piou.fr/certificat-halal/) | 2026-12-10 | La page intitulée certificat halal contient des images documentaires et identifie le 229 rue Saint-Denis. Leur organisme, date, validité et périmètre n'ont pas été lus : aucun statut de certification attribué. Un menu enfant est proposé dans la carte de l'enseigne. |
| n4954891340 | Hélia | non_verifie | [Source](https://restauranthelia.fr/) | 2026-12-10 | Le site identifie Hélia Grands Boulevards au 3 rue Rougemont et présente une cuisine turque. Aucune affirmation halal explicite dans la page consultée ; statut non relevé. |
| n11602300069 | Bay Side | non_verifie | [Source](https://www.bayside.restaurant/en/) | 2026-12-10 | Le site identifie cette adresse à Ivry-sur-Seine et publie ses horaires. Pas d'affirmation halal explicite dans la page consultée. |
| n13987980058 | El Familia | non_verifie | [Source](https://elfamilia.fr/) | 2026-12-10 | Le site de commande identifie le 54 avenue Louis Roche à Gennevilliers, avec grillades, couscous et tajines. Aucun périmètre halal explicite ni justificatif consulté. |
| n1702570598 | Chez Nicos | non_verifie | [Source](https://cheznicos.fr/) | 2026-12-10 | Le site identifie une crêperie au 44 rue Mouffetard. Il propose notamment des crêpes jambon-fromage, sans préciser la nature du jambon ni le statut halal. Ne pas présumer un établissement halal. |
| n599513428 | Caffé Vito | non_verifie | [Source](https://www.caffe-vito.fr/) | 2026-12-10 | Le site identifie l'adresse du 12 rue des Archives. Le menu est intégré depuis un autre site ; aucune déclaration halal exploitable consultée. |
| n2847602303 | O'Soleil | non_verifie | [Source](https://couscoustolbiac.fr/) | 2026-12-10 | Le site du bar-restaurant annonce du couscous sur place et à emporter, tous les jours sauf lundi. L'absence de déclaration halal explicite ne permet pas de confirmer le statut ni la présence ou l'absence d'alcool. |
| n6893770636 | Snooze | non_verifie | [Source](https://www.thefork.fr/restaurant/snooze-r825553/menu) | 2026-12-10 | La plateforme identifie des options halal sans établir le périmètre intégral. Le prix moyen de 20 € correspond à entrée/plat ou plat/dessert, hors boissons, calculé sur les prix fournis par le restaurant. |
| n11400030055 | Osè African Cuisine | non_verifie | [Source](https://www.oseafricancuisine.com/) | 2026-12-10 | Le site de l'enseigne identifie le 14 rue du Rocher à Paris 8e et les services de réservation, retrait et livraison. Les indications halal trouvées pour d'autres succursales ne sont pas transposées à cette adresse. |
| n2327299563 | Paris Milan | partiel | [Source](https://www.restaurantparismilan.fr/) | 2026-12-10 | La carte du restaurant au 11 rue Elsa Morante indique une salade César halal, mais comprend aussi jambon de pays, charcuterie et vins. Le reste des viandes et la séparation des préparations ne sont pas établis. |
| n687218546 | Sabay Oi | declare | [Source](https://sabay-oi.fr/) | 2026-12-10 | Le site du restaurant présente la cuisine et les ingrédients comme intégralement halal et certifiés. Aucun certificat nominatif ni date de validité consulté. |
| n10078448617 | Pizzeria Cordial | non_verifie | [Source](https://pizzeriacordial.fr/) | 2026-12-10 | Le site propose des pizzas et mentionne du jambon sans en préciser la nature. Aucun statut halal explicite ni justificatif trouvé sur la page consultée ; les prix de pizzas ne démontrent pas le halal. |

### Alertes à instruire, sans suppression automatique
- Baba Kitchen (n3290200271) : domaine associé présente maintenant du contenu jardin/maison (https://www.babakitchen.fr/). Mama Nissa (n286696657) : domaine associé affiche du contenu de voyage général (https://www.mamanissa.fr/). Ne pas les utiliser comme preuve ; rechercher une nouvelle adresse officielle et vérifier l'activité. Ces deux fiches ne sont pas comptées dans ce lot.
- L'Hal'igot (n9060354617) : ancienne carte retrouvée, mais signalement de fermeture définitive dans un article/annuaire. Activité non confirmée, ne pas réutiliser l'ancien menu comme tarif actuel. Source de piste https://anousparis.fr/people-paris/aligot-halal-polemique-traditions-48458.
- La Kazdalerie (n11613272021, n5719678691) : les deux adresses présentes dans OSM n'apparaissent pas dans la liste actuelle du site https://www.lakazdalerie.fr/ ; ne pas transposer les horaires de Châtelet. Contrôle de fermeture/déménagement nécessaire.
- AVS : annuaire officiel https://avs.fr/etablissements/ disponible via interface dynamique, aucune fiche nominative avec certificat/périmètre/validité n'a été récupérée dans ce lot. Pas de certification inventée.
- Sites Lezz-Et, Bellissimo Piatto, Chic'n Burger, Hanchi et d'autres : accès impossible dans l'outil ; à revoir. Une erreur de chargement n'est pas une preuve de fermeture.

### Bilan cumulé
- 396 entrées, 51 avec recensement initial daté, dont 35 déclarées, 2 partielles et 14 recensées sans confirmation suffisante. 359 non vérifiées dans la base totale. Aucun certificat nominatif vérifié.
- 8 fiches avec prix de plats structurés, 45 prix au total ; 1 prix moyen de repas sourcé (Snooze, hors boissons) ; 2 prix de plats explicitement halal dans notes partielles et 1 prix moyen de plat dans une note (Babi), non inclus dans les prix structurés. Pas d'invention de budget moyen.
- Le seuil numérique de 50 recensements initiaux est franchi, mais l'objectif de 50 fiches approfondies et contrôlées n'est pas atteint. Les vérifications réelles de certification, fermeture, menus, alcool et équipements restent nécessaires.
- Aucun contact direct, pas de visite ni collecte OSM nouvelle. Les corrections sont persistées dans overrides et l'instantané, sans changer le nombre de restaurants. CI nouvelle à confirmer. Aucune fusion ni publication.
