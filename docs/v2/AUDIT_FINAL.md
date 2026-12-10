# Audit final documentaire — Tayyib V2.1

**Date :** 10 décembre 2026. **Référence auditée :** `af4ba9120657c368760476df28215507e660605c` ; PR #4 ouverte, branche `refonte-qualite-v2`. **VERDICT : NON VALIDÉ — NE PAS FUSIONNER.**

Cette étape clôt la documentation disponible, pas la recette technique. Aucun nouveau développement ni audit global. Les constats historiques sont attribués à Claude ; les résultats CI sont vérifiés dans les journaux. Les tests locaux n'ont pas été relancés (clonage impossible : DNS). Voir TEST_REPORT.md et PERFORMANCE_REPORT.md. Les tests effectués par GitHub sont ceux du ref de fusion de recette, pas une fusion réelle.

## 1. Anomalies P0–P3 : suivi

Les identifiants P0-1 etc. reprennent historique-rapport-etape1.md ; les N-01 etc. ci-dessous reprennent AUDIT_INITIAL.md (distincts des N-2 à N-4 de la seconde passe). « Corrigé annoncé » signifie que la documentation/les commits le décrivent ; « testé CI » signifie qu'un cas couvrant le sujet est passé, pas que toutes ses variantes sont prouvées.

| ID | Constat | Statut |
|---|---|---|
| P0-1 à P0-3 | Affirmations halal, viande et alcool déduites d'OSM | Corrigé annoncé ; tests halal/données CI réussis |
| P0-4, P0-5 | Justificatifs fournisseurs et certification insuffisants | Corrigé annoncé ; tests halal CI réussis |
| P0-6 | Expiration du statut | Corrigé ; tests E2E certificat expiré et échéance après build réussis |
| P0-7 | Logique halal dupliquée | Corrigé annoncé ; 13 cas JS et Python passent |
| P0-8 | Surprends-moi contourne les contraintes | Corrigé annoncé, tests outils réussis ; pas de relecture exhaustive |
| P0-9 | Prix de plat assimilé au repas, prix non sourcés | Corrigé annoncé ; test prix non sourcé réussi ; tri final sans relecture indépendante |
| P0-10, P0-11 | Familles et synonymes abusifs | Corrigé annoncé ; tests données/outils réussis |
| P0 (audit initial #5) | AdSense sans accord | Corrigé techniquement ; consent_gate réussi ; CMP certifiée à choisir avant activation |
| P0/N-10 | Mentions légales incomplètes | OUVERT propriétaire ; garde-fou de publication ajouté |
| P1-1 | Contrastes | Corrigé annoncé (axe historique) ; accessibilité de terrain N/E |
| P1-2 | Cibles carte / libellés | Partiel ; marqueurs proches ; liste équivalente annoncée |
| P1-3/N-01 | Navigation mobile | Corrigé ; test cinq entrées réussi |
| P1-4 | Comparateur sur HTML | Corrigé annoncé ; débordement 320 px ouvert séparément |
| P1-5 | Recherche limitée / filtres perdus | Corrigé annoncé ; recherche et conservation des critères testées |
| P1-6 | Validation des budgets | Corrigé annoncé ; tests outils réussis |
| P1 (audit initial #7, #8) | Formulaire et faux succès de stockage | Corrigé ; E2E formulaire, stockage bloqué/corrompu réussis |
| P1/N-02 | Administration publique | Corrigé annoncé ; contrôle check_site dans build de recette réussi |
| P1/N-03, N-04 | Géolocalisation élargie | Corrigé ; tests recherche, alertes et OMQ réussis |
| P1/N-05 | Liste OSM vide ou chute | Corrigé ; tests garde-fous réussis |
| P1/N-06 | Statut rétrogradé figé | Corrigé annoncé ; tests halal communs réussis |
| P1/N-07 | Photos Pexels externes | Corrigé annoncé ; contrôle recette et test appels tiers désactivés réussis |
| P1/N-08 | Liens externes dangereux | Corrigé ; tests XSS et URL hostiles réussis |
| P1 (nouveau constat CI) | Débordement à 320 px : accueil +43 px, comparateur +17 px | OUVERT ; Chromium et Firefox échouent |
| P1 (validation) | WebKit non exécuté, Android non testé | OUVERT ; blocage environnement WebKit et absence de recette Android |
| P2-1 | SEO titres dupliqués / h1 carte | Corrigé annoncé dans audit historique ; pas de nouveau crawl |
| P2-2 | LCP / performance de la carte | OUVERT ; Lighthouse 81 < 90 ; critère de validation |
| P2-3, P2-4 | Ramadan / promesse notifications | Corrigé annoncé ; test calcul Ramadan réussi |
| P2/N-09 | Débordements textes longs | Correction annoncée ; non validée à 320 px (voir nouveau constat CI) |
| P2 (audit initial #12) | Comparateur vide | Non reproduit initialement ; masquage des critères inconnus ajouté selon historique |
| P3-1 | Libellés cuisine en double | Partiel historique, pas de nouvelle revue |
| P3-2 | Tests de parcours non automatisés | CI E2E ajoutée ; validation globale toujours rouge |

## 2. Contre-audit CA-01 à CA-17

Source : description PR, commit [1d55810](https://github.com/azzougriwan-wq/Tayyib/commit/1d55810) et commit [af4ba91](https://github.com/azzougriwan-wq/Tayyib/commit/af4ba91). Bilan annoncé : 14 corrigés sur 17 après relecture, CA-12 propriétaire, CA-04 et CA-16 alors partiels. CA-04, CA-16 et N-2 à N-4 de la seconde passe annoncés corrigés dans af4ba91, **sans nouvelle relecture de l'agent distinct**. Les intitulés originaux CA-08/CA-13 ne sont pas détaillés dans le message de commit ; ne pas les inventer.

| ID | Sujet attesté par les sources | Statut |
|---|---|---|
| CA-01 | Instantané brut OSM / passage léger | Corrigé annoncé ; limite de premier passage complet ci-dessous |
| CA-02 | Priorité et retrait des corrections / notes internes | Corrigé annoncé ; même limite |
| CA-03 | Retrait des mentions vérifiées à échéance | Corrigé ; test E2E correspondant réussi |
| CA-04 | Prix datés/sourcés et tri carte | Correction finale af4ba91 annoncée, sans relecture indépendante |
| CA-05 | Valeurs locales de type incorrect / stockage | Corrigé ; tests stockage réussis |
| CA-06 | Nouveautés sans lieu choisi | Corrigé ; test E2E réussi |
| CA-07 | Gestion des cookies sur la carte | Corrigé annoncé |
| CA-08 | Intitulé non documenté dans les sources consultées | Inclus dans le bilan 14/17 annoncé ; non vérifiable individuellement |
| CA-09 | Valeurs URL et sélecteurs | Corrigé ; test URL hostiles réussi |
| CA-10 | Index sans prototype | Corrigé annoncé |
| CA-11 | Dates valides strictes | Corrigé annoncé ; tests halal JS/Python réussis |
| CA-12 | Adresse Gmail personnelle dans lien de don PayPal | À décider par propriétaire |
| CA-13 | Intitulé non documenté dans les sources consultées | Inclus dans le bilan 14/17 annoncé ; non vérifiable individuellement |
| CA-14 | Échappement JSON intégré | Corrigé annoncé ; E2E XSS réussi |
| CA-15 | Absence de chargement publicitaire double | Corrigé annoncé ; consent_gate réussi |
| CA-16 | Quota stockage et message stockage plein | Correction finale af4ba91 annoncée ; test storage.js réussi ; pas de relecture indépendante |
| CA-17 | Jeton Git non conservé pendant génération | Corrigé annoncé (workflow site.yml) |
| N-2 à N-4 (seconde passe, distincte de N-02 à N-04 de l'audit initial) | Corrections finales de tri, message et libellés signalées | Corrigées dans af4ba91 selon consigne propriétaire et message de commit ; correspondance détaillée ID/libellé non fournie ; pas de relecture indépendante |

## 3. Notation

Grille historique de Claude (étape 1) reproduite, non présentée comme une nouvelle évaluation. Pondérations demandées. Notes V2.1 provisoires uniquement pour les axes disposant de contrôles pertinents ; N/E quand les éléments de validation de l'axe manquent. Un résultat N/E n'est pas un succès. Les tests partiels ne certifient pas l'ensemble d'un axe.

| Axe | Poids % | Étape 1 (historique) | V2.1 provisoire | Justification |
|---|---:|---:|---:|---|
| Fiabilité données | 20 | 9 | 9 (partiel) | Tests halal, prix, données, garde-fous réussis ; couverture réelle des justificatifs non auditée |
| UX/UI | 15 | 8,5 | 8 | Débordements 320 px sur deux navigateurs ; autres largeurs vertes |
| Accessibilité | 10 | 9 | 8,5 | Mesures historiques bonnes, débordement 320 px, cibles carte, lecteur d'écran N/E |
| Performance | 10 | 8,5 | 8,5 | Carte 81, forte variance, aucune nouvelle mesure |
| Sécurité/RGPD | 10 | 8,5 | 8 (partiel) | XSS, liens, consentement et secrets testés ; mentions légales et CMP/exemption non résolues |
| SEO | 10 | 9 | N/E | Pas de nouveau crawl/mesure ; recette contrôle sitemap et liens seulement |
| Qualité du code | 10 | 8,5 | 8 (partiel) | Unitaires verts mais CI E2E rouge, revue finale incomplète |
| Architecture | 5 | 8,5 | N/E | Android non testé et WebKit bloqué ; pas d'audit complet |
| Fonctionnalités | 5 | 9 | 8,5 (partiel) | 35/36 E2E par navigateur ; tous les parcours réels non validés |
| Concept | 5 | 9 | N/E | Pas de test utilisateur ni étude de terrain à cette étape |

Moyenne pondérée historique : **8,75/10**. Nouvelle moyenne globale : **N/E**, les axes N/E ne sont ni remplacés par 9 ni exclus du calcul pour gonfler la note. Les notes provisoires sont des appréciations prudentes, pas des mesures automatiques. Objectif 9/10 par axe non démontré. Zéro P0/P1 ouvert non atteint.

## 4. Anomalies et limites restantes

- P0 : mentions légales incomplètes. check_site.py empêche la publication normale, y compris les actualisations quotidiennes après fusion ; --recette réservé aux tests.
- P1 : débordement accueil et comparateur à 320 px (CI Chromium + Firefox).
- P1 validation : WebKit/Safari et Android non exécutés ; Firefox exécuté en CI avec un échec.
- P2 : cibles cartographiques trop proches (WCAG 2.5.8) ; la liste synchronisée est présentée comme alternative équivalente, à confirmer manuellement ; ne pas déclarer la conformité totale.
- P2 : variance Lighthouse jusqu'à 11 points, carte sous 90.
- P2 : passage léger ; une correction retirée de data/overrides.json ne sera annulée correctement qu'après création de data/osm-brut.json au premier passage complet (limite signalée, non reproduite ici).
- P3 : libellés cuisine potentiellement dupliqués, détails CA non disponibles, pas de relecture des corrections finales.

## 5. Décisions propriétaire (aucune inventée ni exécutée)

- Mentions légales : identité éditeur / micro-entreprise et SIRET le cas échéant, directeur de publication, contact, hébergeur.
- CMP certifiée par Google avant activation AdSense selon les exigences applicables ; laisser désactivé jusque-là.
- Vérifier l'éligibilité de GoatCounter à l'exemption de consentement selon critères CNIL avant activation.
- Adresse Gmail personnelle visible dans le lien de don PayPal : décider d'une adresse dédiée.
- Activer le domaine tayyib-paris.fr ultérieurement.
- Adresse de contact / mode d'envoi du formulaire Contribuer à configurer ; clé Google Places à laisser vide conformément à RELEASE_CHECKLIST.md.

## 6. Décision de livraison

Documentation V2.1 uniquement. Ne pas fusionner PR #4 ni déployer. Ne pas lancer une boucle de corrections. Priorité suivante : traiter performance carte en V2.2 et reporter le débordement/compatibilité à la recette ciblée (ou correctif dédié avant V2.4). Revalider tous les critères avant publication. Le workflow de PR existant peut se déclencher automatiquement après le commit documentaire ; il ne publie rien.

Sources : [PR #4](https://github.com/azzougriwan-wq/Tayyib/pull/4), [CI #48549333559](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48549333559), AUDIT_INITIAL.md, CHANGELOG_V2.md, RELEASE_CHECKLIST.md, historique-rapport-etape1.md et commits cités.
