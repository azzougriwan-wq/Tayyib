# Rapport de performance — V2.1 / Tayyib

**Date :** 10 décembre 2026. **Référence :** `af4ba9120657c368760476df28215507e660605c`. **Verdict performance : objectif non atteint.**

## 1. Lighthouse mobile

Médianes de trois passages, avant → après, communiquées par Claude dans la [description de la PR #4](https://github.com/azzougriwan-wq/Tayyib/pull/4), état du 10 décembre 2026. Aucune nouvelle mesure Lighthouse n'a été réalisée en V2.1. Les rapports bruts des trois derniers passages ne sont pas identifiés parmi les fichiers de docs/v2 au commit de référence ; ne pas confondre ces médianes annoncées avec les séries historiques de l'étape 1.

| Page | Avant | Après | Écart | Accessibilité après | Cible performance ≥ 90 |
|---|---:|---:|---:|---:|---|
| Accueil | 93 | 93 | 0 | 100 | Atteinte |
| Carte | 83 | 81 | -2 | 96 | NON |
| Fiche | 98 | 98 | 0 | 100 | Atteinte |
| Ville | 99 | 99 | 0 | 100 | Atteinte |
| On mange quoi ? | 96 | 91 | -5 | 100 | Atteinte |
| Plats | 96 | 95 | -1 | 100 | Atteinte |

Variance annoncée : jusqu'à 11 points entre passages. La baisse de 2 points de la carte ne suffit pas à démontrer une régression statistiquement stable ; sa médiane reste néanmoins sous la cible. La baisse de 5 points d'On mange quoi ? mérite une vérification ultérieure, sans optimisation ici.

Conditions historiques documentées dans AUDIT_INITIAL.md et historique-rapport-etape1.md : Lighthouse 12.8.2, Chrome headless, Linux, mobile simulé/4G lente, serveur local sans compression, jeu de démonstration ; tuiles servies localement dans certaines mesures car accès externe bloqué. Les conditions exactes de chacun des trois derniers passages ne sont pas vérifiables à partir des chiffres résumés. La série initiale archivée (Carte 84, Fiche 99, On mange quoi ? 95, Plats 99) est différente de la série comparative ci-dessus : ne pas les mélanger.

**Ce sont des mesures de laboratoire, et non des Core Web Vitals de terrain.** LCP, INP et CLS au 75e percentile réel : N/E. Les valeurs historiques LCP/TBT/CLS ne sont pas extrapolées au dernier commit. Lighthouse accessibilité ne certifie pas WCAG/RGAA.

## 2. Budgets de poids

Source : [scripts/check_site.py](https://github.com/azzougriwan-wq/Tayyib/blob/af4ba9120657c368760476df28215507e660605c/scripts/check_site.py), section 4. Limites en octets gzip (niveau 9), et non poids brut :

| Ressource | Limite (octets) |
|---|---:|
| tools.js | 30 000 |
| app.js | 20 000 |
| search.js | 12 000 |
| i18n.js | 9 000 |
| styles.css | 10 000 |
| pages.css | 10 000 |
| storage.js | 2 500 |
| halal.js | 2 500 |
| hours.js | 3 000 |
| consent.js | 3 000 |
| data/restaurants.json | 120 000 |
| data/meta.json | 10 000 |
| Chaque page HTML | 40 000 |

Le build de recette CI réussit sur Chromium/Firefox et appelle check_site.py --recette. Cela valide les contrôles exécutés sur ce build, pas les poids exacts en production. Poids individuels actuels et compression réseau réelle : non mesurés.

## 3. Suite proposée (V2.2, non réalisée)

Isoler les mesures, garder une base et des tuiles comparables, profiler le chargement Leaflet/données, rechercher une médiane mobile ≥ 90 sur la carte sans dégrader la liste, les filtres ou l'accessibilité. Ne pas modifier les pages déjà rapides sans preuve de bénéfice. Une fois le site publié, contrôler les Core Web Vitals de terrain si le trafic permet de disposer de données.
