# Tayyib V2.4 — Accessibilité et compatibilité

Base : 270b6c3678e924ac734914fd58a4f1976b5cfca4, PR #4, branche refonte-qualite-v2. Aucun déploiement.

## Résultats définitifs V2.3
[CI](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48564304283) : unitaires, données et contrôle structurel 12 PNG / 3 SVG / manifeste réussis ; Chromium 39/40, Firefox 37/40. Échec partagé à 320 px (accueil +43 px, comparer +17 px), et deux assertions Firefox (tuile et SVG). WebKit : installation bloquée sur ubuntu-latest par libicu74, libvpx9, libxml2, libx264-164. [Lighthouse](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48564304316) : médiane 76 → 77, accessibilité 96 → 96, LCP 6156,25 → 6305,72 ms. Cible 90 non atteinte. Mesures de laboratoire, tuiles synthétiques. Ne pas relancer une boucle d'optimisation.

## Corrections V2.4
- Reflow à 320 px : liens de l'accueil, zones flex/grid, boutons, chips du comparateur, formulaire de recherche et tableau à défilement interne. Pas de overflow-x:hidden global. Causes CSS probables identifiées par lecture statique, à confirmer en CI. Le test existant conserve le même seuil et ajoute le diagnostic des éléments débordants.
- Logo : dimensions intrinsèques explicites dans les trois SVG et le générateur. Le test Firefox précédent échouait sur naturalWidth/complete ; cette correction vise la compatibilité, sans modifier les tracés. À confirmer.
- Le PNG de recette des tuiles était effectivement invalide (décodage Pillow : flux corrompu ; longueur IDAT et CRC non conformes). Remplacement par une tuile synthétique opaque 256×256 construite avec CRC et longueur calculés. Le test strict de décodage/visibilité/zoom est conservé. Ne pas conclure que le défaut de production est prouvé ou résolu avant les tests.
- Carte : commandes de zoom de 44 px, espacement avec géolocalisation, cibles des marqueurs 28 px, rayon de regroupement 76 px, nom accessible des groupes et marqueurs, focus visible, libellés de zoom/recherche FR/EN, association carte/liste, indication de la vue Liste équivalente. En cas d'échec Leaflet, le message reste annoncé lors du repli mobile. La proximité de marqueurs à fort zoom peut subsister : ne pas déclarer WCAG 2.5.8 conforme sans mesure complète ; alternative liste conservée.
- WebKit : runner fixé à Ubuntu 24.04, Playwright 1.49.1 inchangé. Cela vise les dépendances manquantes, pas une garantie de succès ; WebKit n'est pas Safari sur matériel Apple.
- Android : workflow de recette indépendant, compilation debug PR, aucun secret de signature, aucune release. Aucun appel à l'ancien workflow de publication. Couleur de fond alignée sur V2.3. Un APK de test n'établit pas à lui seul la compatibilité sur téléphone.

## Validation
Deux tests E2E supplémentaires : commandes cartographiques et ouverture de fiche en liste au clavier ; comparateur scrollable à 320 px sans débordement global. Tous les tests précédents sont conservés. Pas de test navigateur local du site (clonage indisponible). Les nouveaux résultats doivent être lus dans Actions ; statut **NON VALIDÉ** tant que les tests, le contrôle manuel lecteur d'écran/zoom et Android réel ne sont pas établis. La performance reste ouverte pour V2.6. Aucun changement de données halal, de consentement, de modèle économique ou de publication.
