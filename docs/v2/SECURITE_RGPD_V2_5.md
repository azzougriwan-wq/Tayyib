# Tayyib V2.5 — Sécurité, RGPD et préparation juridique

Branche refonte-qualite-v2, PR 4, base 7fef80eba99d2eb8825e6b2058a73723b2c94bc4. Ne pas fusionner, ne pas déployer.

## État de la V2.4
[Tests](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48582540622) : Chromium 41/42, Firefox 41/42, WebKit 41/42. Unitaires réussis. L'échec commun est le débordement global du comparateur rempli à 320 px (ligne 481) malgré son tableau défilable. Le test n'est ni supprimé ni assoupli. [Compilation APK debug](https://github.com/azzougriwan-wq/Tayyib/actions/runs/48582540623) réussie ; installation et test réels non exécutés. Performance de la carte non validée.

## Mesures V2.5
1. Retrait du lien PayPal exposant une adresse personnelle de la configuration courante. L'ancien lien peut subsister dans l'historique Git, le site public ou le cache ; pas de réécriture historique, ni de modification du site public.
2. Verrou central partagé par build_web et check_site : publicité, statistiques, clé Google Places, PayPal et formulaire externe doivent rester vides. Aucun contournement par --recette. La page synthétique de test du prototype consentement est générée après le contrôle, exclusivement dans le build de recette. Une nouvelle intégration et validation seront nécessaires avant activation. Le prototype n'est pas une CMP certifiée.
3. Vérification des choix publicitaires stockés : type, date réelle, non future, durée maximale de 180 jours ; une valeur malformée n'est plus interpolée. L'application utilise la même vérification que consent.js, sans double règle.
4. Transparence : distinction compte facultatif / contributions, localisation ponctuelle vs coordonnées locales du suivi de proximité, zone déductible via tuiles, caches et stockage. Effacement des coordonnées lors d'un enregistrement de suivi désactivé ou d'une autre zone ; ne pas demander la position pour désactiver. Referrer-Policy strict-origin-when-cross-origin dans les modèles HTML pour limiter la transmission des chemins/requêtes aux tiers.
5. Mentions légales et politique de confidentialité enrichies ; informations inconnues explicitement marquées. Le contrôle exige les deux fichiers et l'absence de champs à compléter, et un contact de forme valide (pas une preuve de fonctionnement). Le workflow Android de production vérifie aussi ce verrou avant compilation/publication ; la compilation debug reste autorisée.
6. Tests de garde-fous ajoutés à npm test, sans suppression des tests existants. Pas de test local complet du site ; CI à vérifier. Pas de prétention à un audit de sécurité exhaustif, un test d'intrusion ou une certification RGPD.

## Décisions du propriétaire avant lancement
- Statut et identité de l'éditeur (non professionnel ou professionnel, EI/SIRET selon le cas), directeur de publication, adresse/téléphone requis, coordonnées de l'hébergeur. Confirmer l'adresse de contact déjà configurée et sa réception.
- Valider les finalités et bases légales, conservation des messages et justificatifs, données professionnelles de personnes physiques, destinataires, information et exercice des droits, transferts et garanties. Le projet est un annuaire sans compte, pas un service sans données personnelles.
- AdSense : choisir CMP certifiée Google/TCF et valider le retrait du consentement, avant activation. Ne jamais vendre un statut halal ou le classement.
- GoatCounter : vérifier la configuration exacte selon les critères CNIL ; pas d'exemption automatique du fait de l'absence de cookies. À défaut, consentement distinct avant mesure.
- Fournir un lien PayPal dédié sans adresse personnelle dans l'URL, et valider le régime de dons et de monétisation.
- Confirmer hébergement compatible avec le modèle économique, domaine tayyib-paris.fr et HTTPS ; ne pas activer ici.

## Références publiques consultées
- https://entreprendre.service-public.gouv.fr/vosdroits/F37351 — mentions d'identification applicables aux entreprises.
- https://www.cnil.fr/fr/conformite-rgpd-information-des-personnes-et-transparence — identité, finalités, bases, destinataires, durées, droits et transferts.
- https://www.cnil.fr/fr/cookies-solutions-pour-les-outils-de-mesure-daudience — conditions et auto-évaluation de l'exemption.
- https://support.google.com/adsense/answer/13554116 — CMP certifiée et TCF pour publicité personnalisée dans EEE, Royaume-Uni et Suisse.
- https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages — journalisation IP pour sécurité.

**Verdict : NON VALIDÉ juridiquement.** Les mesures sont conservatoires et les choix du propriétaire restent bloquants. Pas d'activation externe, pas de fusion, pas de publication.
