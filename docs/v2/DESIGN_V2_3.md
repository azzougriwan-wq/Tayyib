# Tayyib V2.3 — identité visuelle

Branche refonte-qualite-v2, PR #4. Référence : 1f31a57663a6f1f9dc273ce1bd99bbfda824a8b5. Ne pas fusionner ni publier.

## Charte
- Source : logo choisi par le propriétaire, image « Pin Fourche et Cloche ». Vectorisation à partir des contours de cette image, lissés et ramenés à des aplats ; légère approximation des courbes, pas de changement de concept ni de mot-symbole. Le PNG transparent de référence et le SVG sont des variantes du même dessin, pas un certificat halal.
- Palette de marque : vert profond #015025 (prélevé sur le logo), doré #F5B644, blanc #FFFFFF et ivoire #FAF7F2 ; fond sombre #12110F. Vert clair pour les boutons sur fond sombre. Les couleurs sémantiques des niveaux halal, danger, horaires et favoris ne sont pas redéfinies.
- En-tête : pictogramme avec fond blanc pour la lisibilité et lettrage vectoriel, blanc en thème sombre. Titres éditoriaux en Playfair Display, corps et noms de restaurants en police système. Rayons des cartes harmonisés. Menu : lettrage original en blanc sur vert profond.
- Tous les éléments sont locaux, aucun nouvel appel réseau à un prestataire, aucun changement de données, navigation, filtres, consentement ou monétisation.

## Assets
- www/icons/brand-logo.svg : logo complet vectoriel, fond transparent.
- www/icons/brand-logo.png : 512×512, transparent.
- www/icons/brand-pin.svg et brand-wordmark.svg : versions séparées.
- Favicon 64, Apple 180, PWA 192/512, maskable 512, partage Open Graph 1200×630.
- Android : icon-only 1024, foreground transparent 1024 (zone de sécurité), background 1024 et splash clair/sombre 2732. Assets versionnés ; make_icons.py utilise les contours de resources/brand-shapes.json et Pillow uniquement pour une régénération manuelle.
- Le manifeste, le cache hors connexion et la configuration de couleurs du générateur Android ont été actualisés. Aucune compilation ni publication APK demandée.

## Contrôles
- Contrôle structurel de 12 PNG (dimensions, CRC, décompression, transparence requise) et 3 SVG (véritables tracés vectoriels) ajouté à npm test.
- Test E2E : le pictogramme et le lettrage se chargent sur l'accueil et la carte, thème sombre, texte alternatif. CI à consulter ; pas d'affirmation de conformité visuelle avant les tests réels. Le favicon 64 a été décodé avec Pillow et inspecté localement.
- Recette V2.2.1 précédente : Lighthouse médiane 76 → 76, accessibilité 96 → 96, LCP 5909,50 → 6162,98 ms, TBT 54,5 → 47,5 ms ; cible 90 NON ATTEINTE. Chromium 38/39, Firefox 37/39. Échecs : débordement à 320 px (accueil et comparateur) sur les deux ; Firefox échoue également à l'assertion de visibilité complète d'une tuile (tests/e2e/test_site.py:410), cause non isolée. Aucun test supprimé ni assoupli. WebKit bloqué, Android non testé. À traiter V2.4/V2.6. Références [Lighthouse](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48561212131), [tests](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48561212146).
- La V2.3 est une intervention visuelle distincte ; pas de relecture générale, pas de nouveau score. Vérifier la lisibilité du logo, la navigation et les noms de restaurants sur mobile et ordinateur, et l'écran de démarrage réel Android en V2.4. Les mentions légales restent bloquantes.
