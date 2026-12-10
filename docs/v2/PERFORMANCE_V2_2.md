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


## Résultats réels de la V2.2 (10 décembre 2026)

[Mesure comparative #48558934326](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48558934326) : 403 établissements, Chrome 158, Lighthouse 12.8.2, tuiles synthétiques locales identiques de 32 784 octets. Trois mesures par version.

| Mesure médiane | V2.1 | V2.2 |
|---|---:|---:|
| Performance | 72 | 76 |
| Accessibilité | 96 | 96 |
| LCP ms | 6233,10 | 6159,93 |
| TBT ms | 256 | 47 |
| CLS | 0,01 | 0 |
| Octets transférés | 870374 | 871630 |
| Étendue des scores | 19 | 2 |

Scores individuels : 55/74/72 et 76/76/78. Réduction TBT 81,6 %. Échec du seuil ≥90, non de l'exécution des six mesures. Protocole différent des mesures historiques (81/100) ; données de laboratoire uniquement.

[Tests fonctionnels #48559289322](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48559289322) : unitaires/données/secrets réussis ; Chromium 37/38 (112,35 s), Firefox 37/38 (138,57 s). Les deux nouveaux cas cartographiques passent. Unique échec commun : test_layout à 320 px (accueil +43 px, comparateur +17 px), déjà connu. WebKit bloqué à l'installation, Android et Safari réel non testés.

## V2.2.1 — intervention ciblée sur le chemin critique

L'analyse des six rapports bruts [artefact 16411173706](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48558934326/artifacts/16411173706) confirme que le LCP est une véritable tuile Leaflet. Dans les trois passages V2.2, le délai de découverte simulé est de 1,99 à 2,89 s et le délai de rendu après chargement de 2,46 à 2,64 s ; le transfert de cette tuile représente 0,25 à 0,37 s. Le rapport after-2 recense 12 tuiles pour 395 664 octets transférés et signale des ressources bloquant le rendu. Le fondu Leaflet est une piste de correction, non une cause exclusivement démontrée par les rapports.

Modifications limitées à la carte : préchargement conditionnel du CSS Leaflet en même temps que son JS, priorité inférieure demandée pour le préchargement du plugin de regroupement, scripts applicatifs différés dans l'ordre de leurs dépendances (config.js conserve sa balise pour le générateur), désactivation du fondu des tuiles pour les afficher dès qu'elles sont prêtes. Aucun changement de fournisseur, d'étendue, de résolution ou de contenu des tuiles. Aucune image de substitution en production, aucun masquage de l'élément LCP, aucun changement de seuil. Le zoom, les marqueurs et la vue liste restent à valider par la CI ; un test supplémentaire vérifie les tuiles et le zoom.

Le même workflow compare désormais le candidat à V2.2 (2396132c87efa78fe69a1059f513867b5f41932b), dans des conditions identiques entre les deux builds, sans changer le protocole de mesure ni le seuil. Nouvelle mesure : en attente de la CI ; ne pas annoncer un score non observé. Les tuiles de recette sont synthétiques, distinctes des tuiles réelles. Aucun test local du site (clonage bloqué par DNS précédemment). Dernière intervention de cette phase : arrêter les itérations automatiques ; si la cible n'est pas atteinte, documenter le risque et décider séparément d'un changement d'architecture. Ne pas fusionner ni publier.
