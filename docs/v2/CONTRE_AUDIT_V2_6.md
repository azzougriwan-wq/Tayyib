# Tayyib V2.6 — Contre-audit sur preuves et correctifs ciblés

Date : 10 décembre 2026. Référence auditée : 7ba3a8508b902332cd36a3912a01c8f4117e0dc5 (V2.5). Branche refonte-qualite-v2, PR #4. **NON VALIDÉ — NE PAS FUSIONNER.**
Ce contrôle est réalisé par l'assistant ayant participé aux V2.1–V2.5 : il ne s'agit pas d'une relecture indépendante. Périmètre : résultats CI, instantané des données réelles versionnées, documentation, contrôles et portions de code liées aux anomalies. Pas de nouveau crawl public, test d'intrusion, test utilisateur ou test local complet. Les correctifs V2.6 sont candidats, pas des succès démontrés.

## 1. Résultats vérifiés à V2.5
- [CI navigateurs](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48608212152) : Chromium 41/42, Firefox 41/42, WebKit 41/42. 123/126 ; unique échec commun test_compare_scroll_inside_panel_at_320 (ligne 481, débordement page après défilement interne). Les anciens tests layout 320, tuiles, SVG, noms accessibles et zoom passent sur les trois moteurs. Unitaires, données (0 erreur), secrets, garde-fous services, 12 PNG et 3 SVG passent. Build de recette : 571 pages, 476 URL sitemap, 0 erreur structurelle ; --recette autorise uniquement les lacunes documentaires juridiques. Ces chiffres de pages reposent sur le jeu synthétique de recette, pas un crawl de production.
- [Android](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48608212119) : APK debug compilé. Aucun appareil réel ni émulateur testé. Safari Apple non testé (WebKit CI n'est pas Safari sur appareil réel).
- [Lighthouse](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48608212087) : V2.2 76 et V2.5 77 (médianes de 3 passages, protocole de recette synthétique) ; accessibilité 96→96, LCP 5260,27→6308,38 ms, TBT 29→54 ms. Pas de gain établi du LCP, cible 90 non atteinte. Pas de comparaison directe avec les mesures historiques (81/100, protocole différent), ni de Core Web Vitals de terrain.

## 2. Données de production versionnées, distinctes de la recette
Source : www/data/restaurants.json au commit audité, champ updated = 2026-12-07T15:27:26+00:00. Comptage de tous les 396 items, sans déduire le halal du nom ou de la cuisine.

| Indicateur | Nombre |
|---|---:|
| Total | 396 |
| Fast-food / restaurant / café (type brut) | 248 / 144 / 4 |
| Paris (75) / 92 / 93 / 94 | 175 / 54 / 108 / 59 |
| Statut brut non_verifie | 395 |
| Statut brut declare | 1 |
| Tous autres statuts (y compris certification et fournisseurs) | 0 |
| Champ src non vide | 4 |
| Adresse (addr) non vide | 178 |
| Horaires (oh) non vides | 219 |
| Site internet (website) non vide | 137 |
| Estimation de prix (priceEst, valeur truthy) | 252 |
| Prix moyen (prixMoyen, valeur truthy) | 0 |
| Plats (dishes, liste non vide) | 0 |
| Passeport (passport, objet non vide) | 0 |

Ce sont des comptes de présence des champs et statuts bruts, pas des preuves d'exactitude. Le fichier overrides contient 4 corrections edit, 17 add, 0 remove ; son contenu n'est pas assimilé à des fiches effectivement publiées. data/osm-brut.json est absent dans la branche. La première collecte complète est donc nécessaire pour disposer du vrai instantané brut : le passage léger peut jusque-là partir d'une liste déjà corrigée (limite CA-01/02 confirmée dans le code). Aucun accès aux restaurants ni collecte réseau OSM lancé lors de cet audit.

Conclusion : séparation indispensable entre **honnêteté des règles** (tests verts) et **utilité des informations halal effectivement disponibles** (0 preuve structurée dans cet instantané). Les fonctions Plats, Passeport, prix vérifiés ont un potentiel technique mais une couverture réelle actuellement nulle. Aucune note de fiabilité élevée ne doit être déduite des seules données synthétiques. Ne pas modifier artificiellement les statuts. Priorité : sourcing humain et sources officielles/restaurant, date, périmètre, traçabilité, suivi des expirations.

## 3. Notes sur 10 (prudentes, périmètre partiel)
Pondérations historiques conservées. Les notes sont des appréciations motivées, non un résultat mathématique automatique des tests. N/E lorsque l'axe n'a pas été réellement évalué ; aucune moyenne globale calculée si un axe N/E. Les correctifs proposés V2.6 ne sont pas crédités avant validation.

| Axe | Poids | V2.6 (état V2.5 vérifié) | Motif principal |
|---|---:|---:|---|
| Données | 20 | 6,5 | Règles fiables et contrôles verts, mais 0 certification/fournisseur vérifié, 0 passeport, prix vérifiés ou menus ; vérification terrain absente |
| UX/UI | 15 | 8 | Logo intégré, navigation et parcours testés, comparateur rempli 320 px en échec, aucune recette visuelle humaine |
| Accessibilité | 10 | 8,5 | Carte 96, 7 largeurs en test, clavier et liste alternative testés ; WCAG complète, lecteur d'écran, proximité marqueurs et comparateur non validés |
| Performance | 10 | 7,5 | Carte 77, LCP >6 s en laboratoire ; autres scores historiques bons mais pas de nouvelle mesure globale |
| Sécurité/RGPD | 10 | 7,5 | XSS/URL/stockage/consentement et garde-fous testés ; identité, bases, conservation, prestataires et hébergement ouverts ; pas de pentest |
| SEO | 10 | 8,5 (partiel) | Sitemap et liens recette verts, 571 pages ; crawl production/indexation/qualité des fiches non mesurés |
| Code | 10 | 8 | Tests unitaires et 123/126 E2E ; pas de relecture indépendante des changements récents |
| Architecture | 5 | 8 (partiel) | Statique + APK debug compilé, garde-fous OSM ; pas de test appareil, instantané brut absent, hébergement commercial à trancher |
| Fonctionnel | 5 | 8 (partiel) | Parcours synthétiques largement verts, mais comparateur 320 px et fonctionnalités peu alimentées par des données réelles |
| Concept | 5 | N/E | Positionnement pertinent sur le papier ; pas de test utilisateur ni de preuve d'adoption |

Objectif 9/10 sur chaque axe non atteint. Aucune moyenne globale annoncée. L'ancienne note historique n'est pas directement comparable avec ce périmètre élargi aux données réelles.

## 4. Correctifs candidats V2.6
- Comparateur rempli partagé : la notice comporte un bouton long héritant de white-space:nowrap ; la grille de résultat laisse la taille intrinsèque du tableau influencer le calcul. Correctif local (retour à la ligne du bouton, grille minmax(0,1fr), conteneur du tableau positionné et dimensionné avec containment inline-size, badges repliables). Hypothèses de causes issues de lecture statique, à confirmer. Aucun masquage global du débordement. Le test existant conserve le seuil et vérifie avant/après défilement, le bouton et les éléments débordants en cas d'échec.
- Ajout d'un test E2E : consentements anciens, futurs, date impossible et chaîne hostile ne doivent pas charger AdSense dans le prototype isolé. Aucun service réel activé.
- Production : workflows web et APK limités à main même en déclenchement manuel ; contrôle juridique web avant collecte. Pas de modification des règles de PR ni des réglages du dépôt. La publication Android refuse une signature temporaire : exiger un keystore de production pérenne, jamais de création de clé ou manipulation de secrets ici. Checkout sans persistance des identifiants. Le workflow debug reste inchangé.
- Un seul commit candidat ; CI automatique à consulter. Aucun test local, aucune boucle d'optimisation, aucune fusion, aucun déploiement.

## 5. Anomalies ouvertes et seuils de sortie

| Priorité | Sujet | Sortie attendue |
|---|---|---|
| P0 | Mentions légales et politique de confidentialité incomplètes | Décisions propriétaire et contrôle normal sans --recette |
| P1 | Données réelles trop peu documentées | Collecte de preuves réelles ; objectif initial de travail proposé, pas seuil contractuel : 50 fiches documentées en profondeur, puis extension progressive ; distinguer statut déclaré et vérifié |
| P1 | Comparateur 320 px rempli | CI verte sur les 3 navigateurs sans affaiblir les assertions |
| P1 | Carte sous 90 (77), LCP >6 s | Décision architecture/fournisseur et protocole réaliste ; ≥90 en médiane sans masquer LCP ni dégrader les parcours |
| P1 | Appareil Android/iOS, lecteur d'écran non testés | APK debug testé sur Android réel, Safari réel, clavier/lecteur d'écran et zoom |
| P1 | Hébergement et signature de production | Choix propriétaire, vérifier compatibilité modèle économique et signature stable, test de mise à jour |
| P2 | Instantané brut OSM absent | Premier passage complet contrôlé ; test de retrait de correction sur instantané réel |
| P2 | Cibles cartographiques proches | Vérification manuelle WCAG 2.5.8, liste équivalente, pas de conformité globale annoncée |
| P2 | Ancienne adresse PayPal possiblement historique/public | Lien dédié et évaluation du retrait de la version déjà publique ; pas de réécriture sans accord |
| P2 | Notes SEO/perf/accessibilité historiques | Refaire une seule recette globale à la fin, mesures comparables et crawl après lancement |
| P3 | CA-08/CA-13 non documentés individuellement | Relecture indépendante avec accès au dossier d'origine |

CA-12 : retrait du lien courant confirmé par configuration V2.5, propriétaire toujours nécessaire pour le remplacer. Les CA-04/CA-16 et N-2 à N-4 restent annoncés corrigés, sans relecture indépendante ; voir AUDIT_FINAL.md. Pas d'invention d'intitulés historiques.

## 6. Décisions avant V3 et lancement
- Editeur/statut, contact effectivement opérationnel, mentions, bases légales, durées et transferts ; domaine et HTTPS.
- AdSense/CMP certifiée, statistiques GoatCounter (exemption à établir ou consentement), dons et formulaire externe restent verrouillés. Ne pas vendre rang ou statut halal.
- Les conditions GitHub Pages limitent explicitement l'usage comme hébergeur gratuit d'une entreprise en ligne ou d'un site principalement destiné aux transactions commerciales. L'annuaire éditorial gratuit n'est pas automatiquement interdit du seul fait d'une publicité accessoire ; vérifier le modèle concret ou adopter un hébergement compatible avant V3.0. Source officielle consultée : https://docs.github.com/fr/pages/getting-started-with-github-pages/github-pages-limits. Le code source peut rester sur GitHub si l'hébergement change.
- Priorité suivante recommandée : V2.7 qualité éditoriale (50 fiches comme cible de démarrage à confirmer), revue ciblée carte et recette réelle, puis V3.0. Ne pas accumuler d'outils de fidélisation vides sur une base insuffisamment documentée.

**Verdict : NON VALIDÉ.** Développement V2.6 et documentation peuvent être enregistrés, pas autorisation de mise en production.
