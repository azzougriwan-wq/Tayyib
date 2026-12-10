# V2.10 — Recentrage du site web

Date : 10/12/2026. Candidat de base 6ab985d61d6908d916e7792eae8a97d6d83e2d68. PR #4 non fusionnée. Lancement gratuit, monétisation différée. Android hors périmètre.

## État réel avant modifications
396 adresses, 51 sources consultées et datées, 35 déclarations, 2 statuts partiels, 359 non vérifiés, 0 vérification certificat/fournisseur ; 8 fiches de prix de plats, 7 fiches avec champ famille. Les catégories ne couvrent pas toutes des sources : poulet 18/106 recensées, burger 8/61, pizza 3/39, japonais 0/9, marocain 0/4. Les catégories peuvent se chevaucher. Aucun tarif ni statut supplémentaire n'a été inventé. V2.9 tests fonctionnels et unitaires verts, Lighthouse sous objectif.

## Corrections
- Accueil : comptage transparent des fiches, sources et prix, sélection éditoriale uniquement parmi les statuts déclarés/vérifiés dont la source est datée, diversité d'enseignes, remplacement des petits prix estimés par les tarifs relevés. Les catégories affichent nombre d'adresses et nombre recensé, même sans photo. Plus de mise en avant de tables non documentées dans l'accueil.
- Cartes de résultats : prix relevé et date, estimation signalée, prix/horaire manquant explicite, source consultée ou date inconnue. Ouverts maintenant affiche également le statut halal (calculé avec le module partagé) ; titre SEO des fiches ne qualifie plus d'office le restaurant de halal. Découvrir indique la couverture, recherche par plat explicite les limites. Les pages existantes et leurs URL sont conservées.
- Retrait du lien APK du site. Compilation Android de recette uniquement manuelle. Aucune suppression du code Android ni modification du site public.
- Ces changements sont un premier lot web, pas une refonte graphique complète ni un nouveau recensement. Les catégories, guides, budgets, plats, famille et sélections sont encore à alimenter et auditer ; les 51 recensements initiaux ne sont pas 51 fiches approfondies.

## Site test
Le workflow Site test V2.10 produit une archive du site statique complet à partir des 396 fiches versionnées, sans fixtures E2E, sans collecte OSM ni géocodage externe. Contrôle du site en mode recette (verrou juridique seul levé), puis noindex global et robots disallow, sitemap retiré. Aucun déploiement GitHub Pages et aucune configuration de compte modifiée. Les pages juridiques restent à compléter. Le blocage robots ne constitue pas un contrôle d'accès.
- En local : bash scripts/build_preview.sh dist-test/Tayyib puis `cd dist-test && python3 -m http.server 8799 --bind 127.0.0.1` et ouvrir http://127.0.0.1:8799/Tayyib/. Le ZIP contient le dossier Tayyib et les instructions.
- Pour une URL HTTPS distincte accessible sur téléphone : hébergement de préproduction dédié, p. ex. Vercel connecté par le propriétaire ; adapter SITE_URL à l'URL de préversion, build bash scripts/build_preview.sh dist et servir dist. Pas de connexion, paiement, publication ou URL inventée. Ne jamais connecter un projet de préproduction à un déploiement automatique de main sans validation ; utiliser une préversion isolée et, si possible, protégée.
- Tests automatiques à lire, recette visuelle à réaliser sur navigateur réel. Aucun objectif 9/10 déclaré atteint. Aucun recours à Claude.
