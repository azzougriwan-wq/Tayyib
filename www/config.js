/* Réglages de Tayyib. Les valeurs entre __doubles_tirets__ sont remplies
   automatiquement par GitHub lors de la publication : ne pas les modifier. */
window.TAYYIB_CONFIG = {
  appName: 'Tayyib',

  // Adresse publique du site et de la liste (remplies automatiquement)
  siteUrl: '__SITE_URL__',
  remoteDataUrl: '__SITE_URL__data/restaurants.json',
  // V2.10 : site web prioritaire ; lien Android retiré de l'interface.
  apkUrl: '',

  // DONS — colle ici ton lien PayPal.Me (ex. 'https://paypal.me/tonpseudo')
  // V2.5 : désactivé jusqu'à validation d'un lien dédié sans adresse personnelle publique.
  paypalDonateUrl: '',

  // CONTACT — adresse affichée dans les mentions légales et pour signaler une erreur.
  // Conseil : crée une adresse dédiée plutôt que ton adresse personnelle.
  contactEmail: 'contact@tayyib-paris.fr',

  // FORMULAIRE « Proposer un restaurant / signaler une erreur » (ex. un Google Form).
  // Vide = l'appli affiche l'adresse de contact à la place.
  suggestFormUrl: '',

  // Fond de carte OpenStreetMap (gratuit pour un trafic modéré, attribution obligatoire)
  tiles: {
    url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">contributeurs OpenStreetMap</a>',
    maxZoom: 19
  },

  // STATISTIQUES (site uniquement) — code GoatCounter (ex. 'tayyib' pour tayyib.goatcounter.com) :
  // V2.5 : laisser vide jusqu'à validation de la configuration, des données et du régime de consentement.
  goatcounterCode: '',

  // NOTE GOOGLE — clé API Google Places (New). Vide = lien « Voir les avis Google » seulement.
  googlePlacesKey: '',

  // PUBLICITÉ (site uniquement) — identifiant AdSense 'ca-pub-…' et numéro d'emplacement.
  // V2.5 : laisser vide jusqu'à intégration et validation d'une CMP certifiée. Le build bloque toute activation.
  ads: { adsenseClient: '', listSlot: '', every: 12 }
};
