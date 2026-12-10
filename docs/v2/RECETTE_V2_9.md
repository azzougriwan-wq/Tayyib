# Tayyib V2.9 — Recette de pré-lancement gratuit

Date : 10 décembre 2026. Candidat fonctionnel testé : V2.8, 3df70657efec99bfef4216a79baa6cf5c27d5c9c. PR #4, branche refonte-qualite-v2. **Pas d'autorisation de fusion ou publication.**

## État réel
- [Tests navigateurs](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48625778941) : 46/46 Chromium (127,68 s), Firefox (170,82 s), WebKit (176,23 s). Total 138/138. Unitaires verts. Les nouveaux tests du démarrage parallèle passent. WebKit CI n'est pas Safari sur appareil réel.
- [Benchmark](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48625778953) : 76 → 77, accessibilité 96 → 96, LCP 5,52 → 6,23 s, TBT 111 → 74 ms. Seuil 90 non atteint ; pas de dérogation implicite.
- [Compilation Android](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48625778946) : réussie, [archive debug](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48625778946/artifacts/16445007876) (rétention jusqu'au 17/12/2026). ZIP vérifié : SHA-256 e8438af746bd7dfd4fb2da8d2d462a55416b424551f2a6d094b656bbd692fd71, conforme à l'empreinte GitHub. APK extrait : 5 248 708 octets, SHA-256 30d06dc8960d21c7d1720ff04e2146621c600d5245d5c427a1777a166cec20a7. CRC de l'archive et de l'APK OK ; AndroidManifest.xml, DEX et fichiers web embarqués présents ; 396 fiches dont 51 datées, les six champs de services facultatifs vides. **Ni signature vérifiée cryptographiquement, ni installation, ni exécution sur téléphone.** APK debug de V2.8, pas une release V2.9 ni une version de production.
- V2.9 corrige le timestamp de modification du JSON versionné (date réelle du commit d'enrichissement d9550de, 10/12/2026 19:09:04 UTC). `updated` sert notamment à Android pour savoir si la liste distante est plus récente ; `checked` et les dates par fiche ne changent pas. Le générateur recalcule editorialUpdated à partir des recensements réellement présents ; un test couvre deux passages légers puis retrait d'une correction. Pas de nouveau recensement ni collecte OSM.
- Les workflows de production nécessitent main ET variables explicites TAYYIB_WEB_RELEASE_ENABLED / TAYYIB_ANDROID_RELEASE_ENABLED égales à true ; ne pas les renseigner ici. Les verrous documentaires et de services demeurent. Pas de changement des réglages du dépôt. Les versions antérieurement publiées ne sont pas modifiées.
- Base : 396, 51 recensées (12,9 %), 35 déclarées, 2 partielles, 359 non vérifiées, 0 certificat vérifié ; 8 fiches / 45 tarifs structurés. Deux ajouts non géocodés, alertes doublons/fermetures ouvertes. L'objectif de 50 fiches approfondies reste non atteint.

## Recette manuelle à effectuer (aucune case pré-cochée)

Pour Android : installer uniquement le fichier de recette provenant du workflow indiqué, sur un appareil de test. Vérifier la provenance et ne pas désactiver durablement les protections système. Une version déjà installée peut utiliser une signature différente ; ne pas la désinstaller ni effacer ses données juste pour tester sans sauvegarde et décision explicite. Pour le web : utiliser le build de recette servi sur HTTPS par un environnement autorisé ; aucun hébergement public créé par V2.9. Consigner appareil, système, navigateur, version testée, date et capture/description de tout échec.

| # | Parcours | Résultat attendu | Android réel | Safari iPhone | Web desktop |
|---|---|---|---|---|---|
| 01 | Démarrage, logo, clair/sombre | Interface lisible, aucun écran bloqué | À faire | À faire | À faire |
| 02 | Carte, zoom, marqueur, liste | Tuiles et résultats utilisables, sélection ouvre la fiche | À faire | À faire | À faire |
| 03 | Recherche, filtres, tri | Résultats identiques à critères constants, filtres réinitialisables | À faire | À faire | À faire |
| 04 | Proximité acceptée puis refusée | Distance correcte ; aucun élargissement silencieux si refus | À faire | À faire | À faire |
| 05 | Fiche Casa Rosa et une fiche Quick | Déclaration et sources datées, aucune certification revendiquée par Tayyib | À faire | À faire | À faire |
| 06 | Nouilles Amala, Paris Milan | Statut partiel, avertissement et périmètre lisibles | À faire | À faire | À faire |
| 07 | Le Confidentiel, Casa Rosa, Sabay Oi | Prix et date de carte, pas de prix moyen inventé | À faire | À faire | À faire |
| 08 | Favoris et réglages | Persistance après fermeture, effacement et mode temporaire corrects | À faire | À faire | À faire |
| 09 | Comparaison / On mange quoi ? / Budget | Sur web, tableau défilable à 320 px ; sur APK, uniquement parcours réellement disponibles, noter N/A si fonction web seule | À faire | À faire | À faire |
| 10 | Réseau lent / hors connexion | Liste embarquée ou cache web après visite ; erreur claire si fond non disponible | À faire | À faire | À faire |
| 11 | Clavier, TalkBack/VoiceOver, zoom texte | Navigation et focus utiles, marqueurs nommés, liste alternative ; vérifier cibles proches | À faire | À faire | À faire |
| 12 | Contribuer / signaler une erreur | Adresse de contact confirmée et réception d'un message d'essai autorisé | À faire | À faire | À faire |
| 13 | Aucun appel de monétisation | Aucun script publicitaire/analytics, don ou Google Places déclenché | À faire | À faire | À faire |
| 14 | Installation / mise à jour Android signée | Continuité de signature et conservation des favoris ; debug ne suffit pas | À faire | N/A | N/A |

Ne pas utiliser les certificats fictifs de recette en production. Vérifier également l'absence de fuite de données personnelles lors du signalement. Un contrôle de fonctionnement des liens externes ne doit pas transmettre de message ou de données sans action volontaire.

## Décision de sortie
**Préparation terminée, validation de lancement non acquise.** Avant publication gratuite : recette réelle, correction des échecs bloquants, documents juridiques complets et contact opérationnel, choix du domaine/hébergement et contrôle normal sans --recette. Qualité éditoriale toujours incomplète. Le propriétaire décide explicitement du seuil qualité de lancement ; l'objectif initial de 9/10 et 90 Lighthouse reste non atteint. Signature pérenne et test de mise à jour pour APK de production. Aucune activation commerciale. Voir MONETISATION_PREPARATION.md.
