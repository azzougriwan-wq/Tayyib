# Tayyib V2.2 — performance de la carte

Référence V2.1 : 62de6df134f29fa73443802c91f39c9657ca4e7e. Périmètre : carte web, code partagé Capacitor et tests de non-régression associés. Pas de modification des règles halal, filtres, tarifs, données, fournisseur de tuiles, consentement, classement ni publication.

## Constats et modifications

- Le rapport historique identifie la première tuile comme LCP et une médiane Lighthouse mobile de 81/100 (variance jusqu'à 11 points).
- Auparavant, le démarrage du fond de carte attendait Leaflet **et** le plugin de regroupement. Le fond démarre maintenant dès que Leaflet et son CSS sont prêts ; le plugin peut être préchargé en parallèle, exécuté après Leaflet. Le rendu des marqueurs attend le plugin et reprend les résultats courants. Le repli sans regroupement est conservé.
- Une vue liste mobile masquait la carte par visibility:hidden, sans annuler sa largeur ; le code pouvait ainsi charger Leaflet malgré l'absence de carte visible. Le démarrage et le préchargement sont maintenant conditionnés à la vue effective (double vue sur ordinateur conservée).
- La date de Paris était recalculée par établissement puis par ligne. Elle est désormais calculée par lot/rendu, sans persistance au-delà de l'opération. Le tri français réutilise un Intl.Collator au lieu de localeCompare avec options à chaque comparaison.
- Les paramètres URL sont lus avant le premier chargement des données pour éviter les tris/rendus complets en double et ne plus dessiner initialement les résultats non filtrés.
- Deux tests E2E ciblés couvrent le chargement à la demande et le repli sans plugin ; les autres tests restent inchangés.

## Validation

- Le clonage direct est bloqué dans l'environnement ChatGPT (DNS github.com) : aucun build, test navigateur local, ni mesure Lighthouse nouvelle n'a pu être exécuté ici. Les tests ajoutés seront exécutés par le workflow PR existant. Ne pas assimiler leur présence à un succès.
- La mesure Lighthouse historique 81/100 reste le dernier chiffre de référence ; aucun score après V2.2 n'est annoncé. Cible : médiane ≥90 sur trois passages comparables, accessibilité et parcours non dégradés.
- Pour une mesure contrôlée : construire les deux commits avec le même jeu de données, MINIFY=1, mêmes tuiles locales de recette, même version Lighthouse 12.8.2, même navigateur et profil mobile, serveur local sans autres processus de test concurrents. Effectuer trois passages indépendants à cache froid par version ; comparer médiane, LCP, TBT, CLS et octets transférés. Conserver les rapports JSON et noter les conditions. La comparaison ainsi obtenue est une mesure de laboratoire, pas de terrain.
- Le test à 320 px de l'accueil/comparateur reste un défaut connu, hors périmètre V2.2. WebKit, Safari réel et Android restent non validés. Mentions légales toujours bloquantes.
- Verdict : NON VALIDÉ tant que la mesure et les tests n'établissent pas l'objectif. Ne pas fusionner, ne pas déployer.
