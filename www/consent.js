/* Consentement et services tiers du site (publicité AdSense, statistiques GoatCounter).
   Règles :
   - Aucun service non configuré n'est appelé (ce fichier n'est même pas chargé si rien n'est configuré).
   - Publicité : le script Google n'est chargé qu'après un « Accepter » explicite. Refuser est aussi simple
     qu'accepter (deux boutons de même poids). Le choix se retire à tout moment via « Gérer les cookies ».
   - Prototype de recette uniquement en V2.5 : la configuration de production bloque AdSense et GoatCounter.
   - Statistiques GoatCounter : chargées seulement si configurées et si la personne n'a pas choisi
     « Ne pas compter mes visites ». L'exemption de consentement est À VÉRIFIER par le propriétaire (CNIL).
   Configuration : <script type="application/json" id="consent-cfg">{"ads":"ca-pub-…","gc":"code"}</script> */
(function () {
  'use strict';
  var cfgEl = document.getElementById('consent-cfg');
  var cfg = {};
  try { cfg = cfgEl ? JSON.parse(cfgEl.textContent) : {}; } catch (e) { cfg = {}; }
  var S = window.TayyibStore;
  var VERSION = 1;
  var adsLoaded = false;

  function choice() {
    var c = S ? S.get('consent', null) : null;
    if (!c || c.v !== VERSION || typeof c.ads !== 'boolean' || typeof c.date !== 'string' ||
        !/^\d{4}-\d{2}-\d{2}$/.test(c.date)) return null;
    var day = Date.parse(c.date + 'T00:00:00Z'), now = Date.now();
    // Un ancien choix, une date impossible ou une valeur injectée ne vaut pas consentement.
    if (!Number.isFinite(day) || new Date(day).toISOString().slice(0, 10) !== c.date ||
        day > now || now - day >= 180 * 86400000) return null;
    return c;
  }
  function save(ads) { return S ? S.set('consent', { v: VERSION, ads: !!ads, date: new Date().toISOString().slice(0, 10) }) : false; }
  function noCount() { return S ? S.get('nocount', false) === true : false; }

  function loadAds() {
    if (adsLoaded || !cfg.ads) return;
    adsLoaded = true;
    var s = document.createElement('script');
    s.async = true; s.crossOrigin = 'anonymous';
    s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + encodeURIComponent(cfg.ads);
    document.head.appendChild(s);
    Array.prototype.forEach.call(document.querySelectorAll('ins.adsbygoogle'), function (el) {
      el.closest('.ad') && el.closest('.ad').removeAttribute('hidden');
      try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch (e) { /* bloqueur */ }
    });
  }
  function loadStats() {
    if (!cfg.gc || noCount() || document.querySelector('script[data-goatcounter]')) return;
    var s = document.createElement('script');
    s.async = true; s.src = 'https://gc.zgo.at/count.js';
    s.setAttribute('data-goatcounter', 'https://' + cfg.gc + '.goatcounter.com/count');
    document.body.appendChild(s);
  }

  function panel(open) {
    var old = document.getElementById('consent');
    if (old) old.remove();
    if (!cfg.ads) return;
    var c = choice();
    if (!open && c) return;
    var box = document.createElement('section');
    box.id = 'consent'; box.className = 'consent'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'false');
    box.setAttribute('aria-labelledby', 'consentT');
    box.innerHTML = '<h2 id="consentT">Publicité et cookies</h2>' +
      '<p>Tayyib peut afficher des publicités Google pour financer le site. Elles utilisent des cookies. ' +
      'Elles n’influencent ni les résultats, ni le comparateur, ni les statuts halal. Sans votre accord, aucun script publicitaire n’est chargé.</p>' +
      (c ? '<p class="consent-now">Choix actuel : <strong>' + (c.ads ? 'publicité acceptée' : 'publicité refusée') + '</strong> (' + c.date + ').</p>' : '') +
      '<div class="consent-acts"><button type="button" class="btn" data-consent="no">Refuser</button>' +
      '<button type="button" class="btn" data-consent="yes">Accepter</button></div>' +
      '<p class="consent-more"><a href="' + (cfg.base || '/') + 'confidentialite.html">En savoir plus</a></p>';
    document.body.appendChild(box);
    box.addEventListener('click', function (e) {
      var b = e.target.closest('[data-consent]');
      if (!b) return;
      var yes = b.getAttribute('data-consent') === 'yes';
      var wasYes = adsLoaded;
      var ok = save(yes);
      box.remove();
      try { document.dispatchEvent(new CustomEvent('tayyib-consent', { detail: { ads: yes } })); } catch (err) { /* ancien navigateur */ }
      if (yes) loadAds();
      else if (wasYes) { location.reload(); return; } // le script déjà chargé ne peut être déchargé : on recharge la page
      if (!ok) note('Choix appliqué pour cette visite seulement : ce navigateur n’enregistre rien. Il vous sera redemandé.');
      var opener = document.querySelector('[data-consent-open]');
      if (open && opener) opener.focus();
    });
    if (open) { var f = box.querySelector('button'); if (f) f.focus(); }
  }
  function note(txt) {
    if (window.Tayyib && window.Tayyib.toast) { window.Tayyib.toast(txt); return; }
    var p = document.createElement('p');
    p.className = 'toast show'; p.setAttribute('role', 'status'); p.textContent = txt;
    document.body.appendChild(p);
    setTimeout(function () { p.remove(); }, 5000);
  }

  document.addEventListener('click', function (e) {
    if (e.target.closest('[data-consent-open]')) { e.preventDefault(); panel(true); }
  });

  var c = choice();
  if (c && c.ads) loadAds();
  panel(false);
  loadStats();

  window.TayyibConsent = {
    open: function () { panel(true); },
    choice: choice,
    setNoCount: function (on) { var ok = S ? S.set('nocount', !!on) : false; if (on) { /* la page en cours a déjà été comptée si le script était chargé */ } else loadStats(); return ok; },
    noCount: noCount,
    config: function () { return { ads: !!cfg.ads, stats: !!cfg.gc }; }
  };
})();
