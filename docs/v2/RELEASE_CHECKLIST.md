# Liste de contrôle avant publication — Tayyib

Rien n'est publié tant que le propriétaire n'a pas coché cette liste et fusionné lui-même. Aucune fusion automatique.

## 1. Décisions du propriétaire (bloquantes)

- [ ] **Mentions légales** : nom de l'éditeur, contact, hébergeur. Non inventées par Claude : `www/mentions-legales.html` doit être complété par le propriétaire. **`check_site.py` bloque la publication tant que des champs entre crochets restent** (le site de recette utilise `--recette` pour lever ce seul blocage).
- [ ] **Adresse de contact** (`contactEmail` dans `www/config.js`) ou formulaire (`suggestFormUrl`) pour la page Contribuer. Sans eux, la page prépare le texte mais ne propose aucun envoi.
- [ ] **Publicité** : laisser `adsenseClient` vide tant qu'aucune décision n'est prise. Avant de l'activer : Google exige une plateforme de consentement certifiée intégrée au TCF pour les annonces personnalisées en Europe (EEE, Royaume-Uni, Suisse). Choisir entre (a) la plateforme de consentement de Google (« Confidentialité et messages » dans AdSense), qui remplacerait `consent.js` pour la publicité, ou (b) une autre plateforme certifiée. `consent.js` garantit seulement qu'aucun script publicitaire ne se charge sans « Accepter » ; il n'est pas certifié TCF.
- [ ] **Statistiques GoatCounter** : l'exemption de consentement (mesure d'audience sans cookie) est **à vérifier** avec les critères de la CNIL avant activation. L'option « Ne pas compter mes visites » existe déjà.
- [ ] **Clé Google Places** (`googlePlacesKey`) : ne pas la renseigner. Dans un site statique, elle serait publique ; `check_site.py` bloque la publication si elle est remplie.
- [ ] **Domaine** `tayyib-paris.fr` : créer `www/CNAME`, renseigner la variable `SITE_URL` du dépôt, puis activer « Enforce HTTPS » dans GitHub Pages.

## 2. Contrôles automatiques (doivent être verts)

- [ ] `npm test` : horaires, règles halal JS et Python, outils, recherche, contrôle des données, garde-fous OpenStreetMap, coucher du soleil, conversion OSM.
- [ ] `python3 scripts/check_data.py` : 0 erreur.
- [ ] Demande de fusion : `tests.yml` vert sur Chromium, Firefox et WebKit.
- [ ] Après génération : `python3 scripts/check_site.py dist` → 0 erreur (pas de page interne, liens, sitemap, JSON-LD, secrets, services tiers, photos externes).

## 3. Contrôles manuels (15 minutes)

- [ ] Ouvrir l'accueil, la carte, une fiche, « On mange quoi ? », le budget, le comparateur, Contribuer sur un téléphone réel (Android et iPhone si possible).
- [ ] Vérifier une fiche déclarée et une fiche partielle réelle : sources, dates, périmètres et tarifs. Pour le parcours certification, utiliser une fiche synthétique de recette uniquement tant qu'aucun certificat nominatif réel n'est vérifié. Ne pas inventer une certification.
- [ ] Mode avion après une première visite : la carte et les fiches déjà vues s'ouvrent, un message clair s'affiche sinon.
- [ ] Navigation privée Safari : bandeau « Mode temporaire » si le stockage est refusé.

## 4. Publication

1. Après recette et décision explicite de lancement, fusionner la demande de fusion dans `main` (action du propriétaire). Les variables GitHub `TAYYIB_WEB_RELEASE_ENABLED` et `TAYYIB_ANDROID_RELEASE_ENABLED` doivent être explicitement mises à `true` pour autoriser respectivement les workflows de production ; sinon aucun des deux ne s'exécute. Le propriétaire choisit le moment d'activer chacune puis déclenche le workflow correspondant. Ces variables ne sont pas définies par V2.9.
2. Le workflow « Site et liste des restaurants » se lance : tests → mise à jour de la liste → génération → `check_site.py` → déploiement GitHub Pages.
3. Si une étape échoue, **rien n'est déployé** : la version précédente reste en ligne.
4. Vérifier la page publiée, puis `robots.txt` et `sitemap.xml`.
5. Search Console : déclarer le sitemap (variable `GOOGLE_SITE_VERIFICATION`).

## 5. Retour arrière

- **Site** : `git revert <commit fautif>` sur `main`, puis push : le workflow regénère et republie la version précédente du code (avec la liste des restaurants du jour). Relancer une ancienne exécution ne suffit pas : elle refait une mise à jour depuis OpenStreetMap.
- **Liste des restaurants abîmée** : `git log -- www/data/restaurants.json`, puis `git checkout <commit-sain> -- www/data/restaurants.json`, commit, push. Le garde-fou de chute (20 %) empêche déjà une liste vide ou très réduite d'être écrite.
- **Désactiver la publicité ou les statistiques** : vider `adsenseClient` ou `goatcounterCode` dans `www/config.js`, push. `consent.js` n'est alors plus inclus et aucun appel ne part.
- **Application Android** : garder l'APK précédent ; republier l'ancien fichier dans la release GitHub.

## 6. Après publication

- Core Web Vitals de terrain dans la Search Console après 28 jours de trafic (les mesures Lighthouse du rapport sont des mesures de laboratoire).
- Relire chaque lundi les avertissements du workflow (départements non mis à jour, chute refusée).


## Verrou V2.5 — avant tout lancement web OU APK de production

- Publicité, mesure d'audience, Google Places, dons et formulaire externe : champs vides obligatoires dans config.js. Le build et check_site refusent une activation par simple changement de configuration. Toute ouverture demandera une modification contrôlée du garde-fou et une validation adaptée.
- Compléter **les deux** pages juridiques, confirmer le statut d'éditeur, les coordonnées applicables, le contact (adresse existante à vérifier), les bases légales, les durées, les transferts et les garanties. Le workflow APK de production possède également ce verrou ; la compilation debug reste possible.
- PayPal : l'ancien lien contenant une adresse personnelle a été retiré de la configuration de cette branche. Il peut rester dans l'historique Git ou une version déjà publiée. Ne pas réécrire l'historique sans décision spécifique.
- Google : CMP certifiée intégrée TCF avant annonces personnalisées dans les zones concernées. CNIL : pas d'exemption GoatCounter présumée, vérifier la configuration et les critères ou prévoir un consentement distinct. Le prototype consent.js n'est pas une CMP certifiée. Décisions et activation reportées à V3.0.
- Vérifier le domaine et le régime d'hébergement avant monétisation ; aucun domaine activé dans cette intervention.


## Compléments V2.6
- [ ] Confirmer que les contrôles PR sont exigés avant fusion (protection de branche à décider/vérifier par le propriétaire ; aucune modification des réglages GitHub par cet audit).
- [ ] Signature Android pérenne et compatible avec l'APK existant : configurer les secrets de signature via GitHub, sans les communiquer dans un chat. Pas de clé temporaire pour les releases. Vérifier installation et mise à jour sur un appareil. Le workflow debug reste indépendant.
- [ ] Confirmer la compatibilité de l'hébergeur avec le modèle économique AVANT la V3.0. Les conditions GitHub Pages limitent l'usage pour une entreprise en ligne ou les sites principalement transactionnels. Une monétisation éditoriale n'est pas assimilée automatiquement à une interdiction ; vérifier le cas précis, ou migrer vers un hébergement compatible. https://docs.github.com/fr/pages/getting-started-with-github-pages/github-pages-limits
- [ ] Compléter la base éditoriale avec des preuves réelles, datées, sourcées et périmètre explicite. Aucun statut ni prix inventé. Voir CONTRE_AUDIT_V2_6.md.
- [ ] Les workflows web et APK de production sont limités à main, même lors d'un déclenchement manuel. Les verrous documentaires demeurent. Le propriétaire doit néanmoins autoriser la mise en production après recette.


## V2.9 — lancement gratuit, monétisation différée

- Les services publicitaires, statistiques, dons, Google Places et formulaire externe restent désactivés et verrouillés. La monétisation n'est pas un préalable au lancement gratuit. Voir [MONETISATION_PREPARATION.md](MONETISATION_PREPARATION.md).
- La décision de publier le site web et celle de publier un APK signé sont indépendantes. Variables de production opt-in distinctes, à définir par le propriétaire seulement après validation. Aucun changement de variable, protection ou secret GitHub dans V2.9.
- Effectuer [RECETTE_V2_9.md](RECETTE_V2_9.md) sur appareils réels. Le contrôle automatisé ne remplace ni cette recette ni la validation juridique. La cible carte ≥90 demeure ouverte : ne pas déclarer l'objectif 9/10 atteint, ni valider silencieusement une dérogation.


## V2.10 — site web prioritaire
- Le propriétaire a recentré Tayyib sur le site, sur mobile et ordinateur. APK hors périmètre de recette et des critères qualité ; compilations debug sur demande manuelle uniquement. Code Android conservé.
- Préversion distincte du site public : voir [SITE_TEST_V2_10.md](SITE_TEST_V2_10.md). Aucune publication production, aucun changement DNS ou compte sans décision explicite.
- Les rubriques à couverture faible restent identifiées. Déclaration du restaurateur, certification vérifiée et simple consultation ne sont jamais confondues. Continuer le recensement des 396 adresses et la validation visuelle avant la V3.
