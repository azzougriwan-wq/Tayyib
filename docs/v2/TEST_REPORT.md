# Rapport de tests — V2.1 / Tayyib

**Date :** 10 décembre 2026. **Référence :** `af4ba9120657c368760476df28215507e660605c` — PR #4, branche `refonte-qualite-v2`. **Verdict : NON VALIDÉ.**

## Périmètre et provenance

Les résultats ci-dessous ont été lus dans les journaux du [workflow GitHub Actions #48549333559](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48549333559), associé au commit de référence. Le workflow de PR teste le ref de fusion de recette `refs/remotes/pull/4/merge` (sans fusion réelle ni déploiement). Aucun nouveau test local n'a été exécuté : le clonage de GitHub dans l'environnement ChatGPT a échoué avant l'exécution (résolution DNS de github.com impossible). Node 22.16.0 et pytest 9.0.2 étaient disponibles localement mais n'ont pas servi à tester Tayyib. Les résultats ci-dessous ne sont pas présentés comme une nouvelle exécution. Le commit documentaire pourra déclencher automatiquement le workflow de PR existant ; ses résultats ultérieurs ne sont pas anticipés.

### Environnement CI

Ubuntu 26.04, image GitHub Actions ubuntu26/20261129.15 ; CPython 3.12.16 pour E2E, pytest 8.3.4, Playwright 1.49.1. Version exacte Node/Python du job unit : non relevée. Les avertissements de dépréciation Node des actions ne sont pas des échecs de tests du site.

## 1. Tests unitaires et données

Commande : `npm test`. Job [unit](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48549333559/job/149161810601) : succès. Tous les sous-processus chaînés avec && ont abouti :

| Commande | Résultat consigné |
|---|---|
| node tests/test_hours.js | 22 vérifications OK |
| node tests/test_halal.js | 13 cas de statut, tout halal et alcool OK |
| python3 tests/test_halal.py | 13 cas de statut, tout halal et alcool OK |
| node tests/test_tools.js | Recherche par plat, budget, import favoris OK |
| node tests/test_storage.js | Succès réel, mode temporaire, stockage plein, valeurs illisibles OK |
| node tests/test_search.js | Analyse des requêtes OK |
| python3 scripts/check_data.py | 0 erreur, 0 avertissement |
| python3 tests/test_data.py | Statuts, offres, famille, journal et contrôle OK |
| python3 tests/test_fetch_guards.py | Liste vide, panne Overpass, chute, passage quotidien OK |
| python3 tests/test_ramadan.py | Coucher du soleil ±2 min, changement d'heure OK |
| python3 scripts/fetch_osm.py --fixture tests/fixture_overpass.json --out /tmp/tayyib-test.json --min-per-dep 1 | Succès ; 7 restaurants écrits ; départements 92/94 sans résultats, 17 ajouts ignorés faute de position dans la fixture |
| Recherche de secrets (job CI, motifs courants) | Succès ; ne constitue pas un audit de sécurité exhaustif |

Les avertissements sur le jeu OSM de test ne démontrent pas une perte de données de production. Les cas internes non individualisés par le journal ne sont pas inventés.

## 2. Tests de bout en bout

Commandes CI : `bash tests/e2e/build.sh /tmp/tayyib-e2e`, puis `E2E_DIST=/tmp/tayyib-e2e E2E_BROWSERS=<navigateur> python -m pytest tests/e2e -q -rA --junitxml=e2e-<navigateur>.xml`. Site de recette généré, contrôlé avec `--recette`, jamais publié. Le build a réussi sur Chromium et Firefox.

| Navigateur | Résultat | Durée pytest |
|---|---|---|
| [Chromium](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48549333559/job/149161890237) | 35 réussis, 1 échoué | 119,38 s |
| [Firefox](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48549333559/job/149161890310) | 35 réussis, 1 échoué | 154,01 s |
| [WebKit](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48549333559/job/149161890207) | NON EXÉCUTÉ : installation Playwright échouée | — |
| Safari réel | NON EXÉCUTÉ | — |
| Android / APK Capacitor | NON EXÉCUTÉ | — |

Firefox était non exécuté dans l'environnement précédent de Claude ; le journal CI confirme désormais son exécution. WebKit : dépendances libicu74, libvpx9, libxml2, libx264-164 indisponibles sur le runner ; code d'installation 100. Aucun résultat de test WebKit ni Safari ne peut en être déduit.

### Résultat de chaque cas E2E (tests/e2e/test_site.py)

| Cas (paramètre si applicable) | Chromium | Firefox |
|---|---|---|
| test_alerts_area_without_place_is_not_saved | Réussi | Réussi |
| test_alerts_near_me_refused_keeps_zone | Réussi | Réussi |
| test_budget_state_in_url | Réussi | Réussi |
| test_consent_gate | Réussi | Réussi |
| test_do_not_count_me | Réussi | Réussi |
| test_expired_certificate_not_shown_as_verified | Réussi | Réussi |
| test_expiry_passed_after_build_is_degraded_on_display | Réussi | Réussi |
| test_hostile_url_values | Réussi | Réussi |
| test_keyboard_skip_link_and_focus | Réussi | Réussi |
| test_layout [1024] | Réussi | Réussi |
| test_layout [1440] | Réussi | Réussi |
| test_layout [1920] | Réussi | Réussi |
| test_layout [320] | Échec | Échec |
| test_layout [390] | Réussi | Réussi |
| test_layout [430] | Réussi | Réussi |
| test_layout [768] | Réussi | Réussi |
| test_midnight_crossing [2027-01-12T23:59:00+01:00-True] | Réussi | Réussi |
| test_midnight_crossing [2027-01-13T00:30:00+01:00-True] | Réussi | Réussi |
| test_midnight_crossing [2027-01-13T02:01:00+01:00-False] | Réussi | Réussi |
| test_midnight_crossing [2027-01-13T17:59:00+01:00-False] | Réussi | Réussi |
| test_mobile_nav_has_five_entries | Réussi | Réussi |
| test_network_failure_shows_message | Réussi | Réussi |
| test_no_storage_mode | Réussi | Réussi |
| test_no_third_party_call_when_services_disabled | Réussi | Réussi |
| test_omq_near_me_refused | Réussi | Réussi |
| test_omq_state_survives_reload_and_back | Réussi | Réussi |
| test_propose_keeps_every_field | Réussi | Réussi |
| test_search_dropped_filter_survives_reload_and_share_has_no_position | Réussi | Réussi |
| test_search_near_me_refused_does_not_widen | Réussi | Réussi |
| test_slow_network_then_results | Réussi | Réussi |
| test_storage_blocked_no_false_success | Réussi | Réussi |
| test_storage_corrupted_is_cleared_and_reported | Réussi | Réussi |
| test_unsourced_price_not_displayed | Réussi | Réussi |
| test_wrong_type_storage_on_map | Réussi | Réussi |
| test_xss_payloads_are_inert | Réussi | Réussi |
| test_zero_results_offers_way_out | Réussi | Réussi |

### Échec reproductible en CI

`test_layout[chromium-320]` et `test_layout[firefox-320]`, tests/e2e/test_site.py:43 : accueil débordant de **43 px**, comparateur de **17 px**. Assertion `assert not problems`. Les autres largeurs (390, 430, 768, 1024, 1440, 1920) passent dans les deux navigateurs. La cause CSS n'a pas été recherchée à cette étape ; ne pas supposer qu'il s'agit d'une erreur du test.

## 3. Limites et prochaine validation

- La relance locale explicitement demandée (`npm test`, puis `bash tests/e2e/build.sh /tmp/e2e && E2E_DIST=/tmp/e2e python3 -m pytest tests/e2e -q`, limite 25 minutes) n'a pas été possible : aucun de ces deux tests n'a été démarré localement.
- Pas de boucle de relance. La CI automatique existante est distincte d'une relance manuelle.
- Corriger ultérieurement le débordement à 320 px ; résoudre l'environnement WebKit, valider Safari réel et Android.
- Les mentions légales bloquent toujours la publication normale ; le mode recette ne constitue pas une dérogation pour la production.

Sources : [workflow de tests](https://github.com/azzougriwan-wq/Tayyib/blob/af4ba9120657c368760476df28215507e660605c/.github/workflows/tests.yml), [script de recette](https://github.com/azzougriwan-wq/Tayyib/blob/af4ba9120657c368760476df28215507e660605c/tests/e2e/build.sh), journaux CI liés ci-dessus.
