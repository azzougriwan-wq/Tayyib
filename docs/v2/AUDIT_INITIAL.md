# Audit initial — Tayyib (référence `35a2afb`, branche `cuisines-pays-tables`)

**Date :** 10 décembre 2026 · **Auteur :** Claude (agent) · **Statut du code audité :** non publié, non fusionné.

Conventions :
- **[Fait]** lu dans le code ou reproduit.
- **[Mesure]** chiffre obtenu par un outil, avec l'environnement.
- **[Hypothèse]** non vérifié.
- **[Objectif]** cible fixée par la consigne.
- **[Reco]** recommandation.

L'audit détaillé de l'étape 1 (constats P0 à P3 avec fichiers et lignes) est dans `historique-etat-initial-v2.md`. Ce document reprend la **phase 0** de la consigne « objectif 9 » : revérifier, sans présumer, les constats antérieurs sur le commit de référence.

## 1. Phase 0 — constats antérieurs revérifiés au commit `35a2afb`

| # | Constat annoncé | Résultat de la vérification | Priorité |
|---|---|---|---|
| 1 | Le mode « Surprends-moi » contourne les contraintes | **[Fait] confirmé** : le tirage ignorait budget, alcool et exigence halal (`tools.js`, `initEat`) | P0 |
| 2 | Preuve halal insuffisante | **[Fait] confirmé** : « certification » acceptée sans référence ni périmètre ; « fournisseurs » sans document ; pas d'échéance | P0 |
| 3 | Prix sans source ni date | **[Fait] confirmé** : `prixMoyen` sans date ni source compté comme « vérifié » (`priceOf`, `price_info`) ; prix de carte sans source présentés « relevés » avec une source « restaurateur » mise par défaut | P0 |
| 4 | Badges ambigus | **[Fait] confirmé en partie** : la couleur seule distingue les niveaux ; badge « certification » contrasté à 3,26:1 ; la nature de l'information (vérifiée, déclarée, communautaire) n'est pas affichée | P1 |
| 5 | Consentement | **[Fait] confirmé** : AdSense chargé dans `<head>` dès qu'il est configuré, sans accord préalable ; aucun moyen de retirer son accord | P0 (si activé) |
| 6 | Navigation mobile cachée | **[Fait] confirmé** : menu masqué sous 900 px, sans barre de remplacement | P1 |
| 7 | Formulaire qui perd des champs | **[Fait] confirmé** : avec un formulaire externe configuré, `window.open(FORM)` ouvre une page vide, et toutes les saisies sont perdues | P1 |
| 8 | Stockage signalant faussement un succès | **[Fait] confirmé** : `store.set` avale les erreurs ; les messages « Ajouté aux favoris » et « Préférences enregistrées » s'affichent sans condition | P1 |
| 9 | Synonymes abusifs | **[Fait] confirmé** : des plats voisins étaient comptés comme synonymes (exemple : tajine ↔ couscous) | P0 |
| 10 | Recherche qui perd les filtres | **[Fait] confirmé** : les filtres de la carte ne sont pas écrits dans l'adresse (perdus à l'actualisation et au partage) ; la recherche de l'accueil abandonne une partie des critères | P1 |
| 11 | Contrastes | **[Mesure] confirmé** : 170 violations axe-core sur 9 pages, dont `color-contrast` (doré, gris « inconnu ») | P1 |
| 12 | Comparateur vide | **[Fait] non reproduit** : un état vide expliquait déjà quoi faire. Constat voisin : colonnes entières « Non renseigné », sans option pour les masquer | P2 |

## 2. Constats ajoutés pendant cet audit

Ce sont des **[Fait]**, découverts sur la branche de travail : par les tests de bout en bout, par la relecture du code, puis par la contre-relecture d'un agent distinct (identifiants CA-xx, voir `AUDIT_FINAL.md`).

| ID | Constat | Priorité |
|---|---|---|
| N-01 | Barre de navigation mobile affichée **en haut** de l'écran : un en-tête flouté (`backdrop-filter`) devenait le repère de la barre fixe ; la règle corrective de `styles.css` était annulée par `pages.css`, chargé après | P1 |
| N-02 | Tableau de bord `/admin/` publié dans le site (public, même en `noindex`) et cité dans `robots.txt` | P1 |
| N-03 | Recherche « autour de moi » refusée : **tous** les résultats affichés, sans filtre de distance (élargissement silencieux) | P1 |
| N-04 | Nouveautés « autour de moi » refusées : zone élargie à tout le territoire | P1 |
| N-05 | `fetch_osm.py` peut écrire une liste vide si Overpass répond vide partout et qu'aucune liste précédente n'existe ; aucune détection de chute globale | P1 |
| N-06 | Statut rétrogradé figé : une fiche passée « non vérifié » à échéance restait ainsi même après une nouvelle vérification | P1 |
| N-07 | Photos d'illustration chargées depuis Pexels par le navigateur : l'adresse IP des visiteurs est transmise à un tiers | P1 |
| N-08 | Liens externes non filtrés dans les fiches : `website: "javascript:…"` produisait un lien actif | P1 |
| N-09 | Textes longs sans espace : débordement horizontal à 320 px | P2 |
| N-10 | Publication possible avec des mentions légales incomplètes (champs entre crochets) | P0 (légal) |

## 3. Mesures de référence

**[Mesure] Lighthouse 12.8.2, médiane de 3 passages**, profil mobile par défaut (Moto G Power simulé, réseau 4G lente simulée).
- Environnement : Chrome 143 headless, conteneur Linux, serveur `python3 -m http.server` local sans compression.
- Données de démonstration ajoutées localement (`/tmp/demo_overlay.py`, jamais publiées).
- Tuiles de carte servies en local, car l'accès réseau extérieur est bloqué dans cet environnement.

| Page | Perf. | Accessibilité | Bonnes pratiques | SEO | LCP | TBT | CLS | Poids |
|---|---|---|---|---|---|---|---|---|
| Accueil | 93 | 96 | 96 | 100 | 3,08 s | 3 ms | 0,001 | 372 Ko |
| Carte | 84 | 96 | 96 | 100 | 3,88 s | 60 ms | 0,005 | 468 Ko |
| Fiche | 99 | 96 | 100 | 100 | 1,95 s | 25 ms | 0,023 | 170 Ko |
| Ville | 99 | 95 | 100 | 100 | 1,80 s | 25 ms | 0,031 | 149 Ko |
| On mange quoi ? | 95 | 96 | 100 | 100 | 2,75 s | 0 ms | 0,041 | 311 Ko |
| Plats | 99 | 96 | 100 | 100 | 1,87 s | 35 ms | 0,000 | 307 Ko |

- Bonnes pratiques à 96 sur l'accueil et la carte : erreurs console dues aux images Pexels et aux tuiles bloquées dans l'environnement.
- **[Mesure] axe-core 4.11** : 170 violations sur 9 pages (`reference-axe.json`).
- Ces mesures de laboratoire ne sont **pas** des Core Web Vitals de terrain.

## 4. Axes notés N/E au départ

- **Android** : SDK Android absent de l'environnement ; APK ni construit ni testé.
- **Firefox et WebKit** : navigateurs non installables (hôtes de téléchargement Playwright refusés par le proxy).
