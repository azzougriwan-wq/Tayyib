# Tayyib V2.8 — Architecture de démarrage cartographique

Base d9550de8e4d8cb37cc2b0da59d089357404ec296 (V2.7 lot 2), PR #4. Pas de changement de fournisseur, de classement, de règles halal, de données, ni de publication.

## Constats
- Le [benchmark lot 2](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48624711776) n'a produit **aucune mesure** : la préparation a refusé la différence de jeu de données entre V2.2 et V2.7. Ce n'est pas une nouvelle note de performance. Dernières mesures historiques comparables : carte autour de 76–77/100, LCP de plusieurs secondes ; cible 90 non atteinte. Voir CONTRE_AUDIT_V2_6.md.
- [CI lot 2](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48624711964) : unitaires et Firefox verts au moment du relevé ; Chromium et WebKit encore en cours. [APK debug](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48624711921) compilé, non testé sur appareil réel.

## Changement d'architecture limité au démarrage
1. Le document HTML lance immédiatement la requête JSON locale, avec le même cache réseau que précédemment. Une promesse unique est utilisée par app.js (identité de l'URL vérifiée), repli sur la requête historique si le bootstrap est absent. Le chemin dérive du manifeste, donc compatible racine APK et /carte/. Pas de nouvelle requête distante, ni préchargement de tuiles non demandées.
2. En carte mobile ou vue double ordinateur, téléchargement **et exécution** anticipés de Leaflet et chargement réel de sa feuille CSS, en parallèle du reste. Avant : préchargement de ressources puis exécution par app.js. La promesse partagée évite une seconde injection ; le plugin de regroupement reste indépendant du démarrage du fond. En liste mobile, aucun chargement Leaflet avant demande explicite. Le repli liste sur échec du cœur est conservé.
3. En carte mobile, ne plus construire un DOM invisible de 40 résultats à chaque filtre/tri, tout en conservant les compteurs et l'ensemble des résultats en mémoire. La liste est rendue au passage en vue liste et au franchissement de la largeur desktop, sans nouveau téléchargement. Carte et liste côte à côte sur ordinateur.
4. Deux tests E2E supplémentaires : une seule requête JSON/Leaflet, liste mobile à la demande puis resize desktop ; échec du cœur Leaflet et repli liste. Tous les tests existants restent actifs.

## Mesure et décision
- Comparaison directe V2.7 → V2.8, 3 passages à froid par version alternés, même version Lighthouse, même environnement et mêmes tuiles synthétiques. Copie du fichier de données candidat dans le build de référence de recette uniquement, empreintes affichées, assertion d'identité du JSON généré conservée. Le code de référence ne change pas dans Git. Cette correction permet une comparaison équitable après enrichissement éditorial.
- Seuil inchangé (médiane performance ≥90, accessibilité non dégradée). Aucun masque, image de substitution en production, passage liste forcé ni changement de résolution. Détails LCP exportés en plus des rapports complets.
- Pas de test local complet ni mesure nouvelle disponible au moment de ce commit. Ne pas annoncer 90/100 ni attribuer un gain avant la CI. Si la cible reste sous 90, arrêter les micro-optimisations ; évaluer séparément un hébergement de tuiles adapté ou une autre architecture après validation du budget, de la licence, des conditions d'utilisation et de la confidentialité. Le fournisseur OSM actuel et sa politique d'usage restent à respecter.
- Recensement V2.7 non terminé : 51/396 fiches avec date documentaire, 35 déclarées et 2 partielles, 0 certificat vérifié ; ne pas assimiler la performance à une amélioration de fiabilité halal. V2.9 : recette réelle sur appareil, contrôle des verrous juridiques et lecture des résultats.


## Résultats définitifs V2.8

[CI Lighthouse](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48625778953) : données générées identiques (403 entrées dont 7 synthétiques), tuile synthétique 32 784 octets. Trois mesures par version, scores avant 61/76/78, après 77/77/77.

| Indicateur médian | V2.7 | V2.8 |
|---|---:|---:|
| Performance | 76 | 77 |
| Accessibilité | 96 | 96 |
| LCP (ms) | 5520,03 | 6233,51 |
| TBT (ms) | 111 | 74 |
| CLS | 0,01 | 0,01 |
| Octets | 920223 | 921628 |
| Étendue des scores | 17 | 0 |

Le TBT baisse de 33,3 %, mais le LCP augmente de 713 ms (mesure de laboratoire, échantillon limité). Le seuil 90 n'est pas atteint. Pas de preuve d'amélioration du temps d'affichage principal. [Rapports bruts](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48625778953/artifacts/16442384808).

[Tests fonctionnels](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48625778941) : Chromium 46/46, Firefox 46/46, WebKit 46/46, soit 138/138, unitaires verts. [APK debug](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48625778946) compilé, appareil réel non testé. Arrêt des micro-optimisations ; la décision d'architecture cartographique est séparée du lancement gratuit et de la monétisation.
