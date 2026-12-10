/* Tayyib — logique de l'appli (site et APK). Aucune dépendance hormis Leaflet pour la carte. */
(function () {
  'use strict';

  var CFG = window.TAYYIB_CONFIG || {};
  var I18N = window.TAYYIB_I18N || { fr: {} };
  var H = window.TayyibHours;
  var IS_NATIVE = !!(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform());
  var IS_ANDROID = /Android/i.test(navigator.userAgent);
  // Sur le site, la carte est servie depuis /carte/ : les fichiers communs sont un dossier plus haut
  var ROOT = window.TAYYIB_ROOT || '';
  // Les pages villes et cuisines n'existent que sur le site web, pas dans l'APK
  if (IS_NATIVE) { var seoLink = document.getElementById('seoLink'); if (seoLink) seoLink.remove(); }
  var DEPS = ['75', '92', '93', '94'];
  var PRICES = ['lt15', '15-30', 'gt30'];
  // Transparence halal : du plus vérifié au moins vérifié
  var LEVELS = ['certification', 'fournisseurs', 'declare', 'partiel', 'non_verifie', 'contradictoire'];
  var VERIFIED = ['certification', 'fournisseurs'];
  var KINDS = ['restaurant', 'boucherie', 'boulangerie', 'traiteur'];
  // Catégories « classiques » (type de plat) ; les autres sont des cuisines par pays
  var DISH_KEYS = ['pizza', 'burger', 'poulet', 'kebab', 'tacos', 'sandwich', 'pates', 'sushi', 'grillades', 'couscous',
    'brunch', 'crepes', 'salades', 'poisson', 'desserts', 'glaces', 'salon_the'];
  var PAGE = 40;

  function configured(v) { return typeof v === 'string' && v.length > 0 && v.indexOf('__') < 0; }

  /* ---------- Stockage local (favoris, préférences) ---------- */
  // Module commun www/storage.js : mode temporaire si l'appareil refuse d'enregistrer
  var store = window.TayyibStore;

  var HAL = window.TayyibHalal;
  function defaultFilters() {
    return { q: '', cuisines: new Set(), prices: new Set(), deps: new Set(), levels: new Set(), kinds: new Set(), fam: new Set(),
      openNow: false, terrace: false, takeaway: false, delivery: false, reservation: false, wheelchair: false,
      alcohol: 'any', favOnly: false };
  }

  var navLang = (navigator.language || 'fr').slice(0, 2);
  var state = {
    lang: store.get('lang', navLang === 'en' ? 'en' : 'fr'),
    theme: store.get('theme', 'auto'),
    view: store.get('view', 'map'),
    sort: 'name',
    items: [],
    byId: new Map(),
    meta: null,
    results: [],
    shown: PAGE,
    favs: new Set(store.get('favs', [])),
    filters: defaultFilters(),
    userPos: null,
    map: null, cluster: null, meMarker: null, iconCache: {},
    installEvt: null,
    adsLoaded: false
  };

  /* ---------- Outils ---------- */
  function $(s, root) { return (root || document).querySelector(s); }
  function $all(s, root) { return Array.prototype.slice.call((root || document).querySelectorAll(s)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function t(key, vars) {
    var dict = I18N[state.lang] || I18N.fr;
    var s = dict[key] != null ? dict[key] : (I18N.fr[key] != null ? I18N.fr[key] : key);
    if (vars) Object.keys(vars).forEach(function (k) { s = s.split('{' + k + '}').join(vars[k]); });
    return s;
  }
  function norm(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  }
  function icon(id) { return '<svg aria-hidden="true"><use href="#i-' + id + '"/></svg>'; }
  function debounce(fn, ms) { var h; return function () { var a = arguments; clearTimeout(h); h = setTimeout(function () { fn.apply(null, a); }, ms); }; }
  function countLabel(n) { return n === 0 ? t('count.zero') : n === 1 ? t('count.one') : t('count.many', { n: n.toLocaleString(state.lang === 'fr' ? 'fr-FR' : 'en-GB') }); }
  function distance(a, b) {
    var R = 6371000, rad = Math.PI / 180;
    var dLat = (b.lat - a.lat) * rad, dLon = (b.lon - a.lon) * rad;
    var x = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
    return 2 * R * Math.asin(Math.sqrt(x));
  }
  function fmtDist(m) {
    if (m < 950) return Math.round(m / 10) * 10 + ' m';
    return (m / 1000).toLocaleString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { maximumFractionDigits: 1 }) + ' km';
  }
  function fmtDate(iso) {
    try { return new Date(iso).toLocaleDateString(state.lang === 'fr' ? 'fr-FR' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric' }); }
    catch (e) { return iso; }
  }

  var toastTimer;
  // Bandeau unique quand l'appareil n'enregistre rien ou qu'une donnée locale était illisible
  function storageNotice(kind) {
    var id = 'storeNotice', el = document.getElementById(id);
    if (!el) { el = document.createElement('p'); el.id = id; el.className = 'store-notice'; el.setAttribute('role', 'status'); document.body.insertBefore(el, document.body.firstChild); }
    el.textContent = t(kind === 'corrupted' ? 'store.corrupted' : kind === 'nostore' ? 'store.nostore' : 'store.memory');
  }
  function toast(msg) {
    var el = $('#toast');
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, 2600);
  }

  /* Liens externes : nouvel onglet sur le site, navigateur du téléphone dans l'APK */
  // Liens externes : http(s) seulement (jamais javascript:, data:…), sinon rien n'est affiché
  function safeUrl(u) { return typeof u === 'string' && /^https?:\/\/[^\s"'<>`]+\.[^\s"'<>`]+$/i.test(u.trim()) ? u.trim() : null; }
  function extLink(href, label, iconId, cls) {
    href = safeUrl(href);
    if (!href) return '';
    return '<a class="' + (cls || 'act') + '" href="' + esc(href) + '" target="_blank" rel="noopener" data-ext>' +
      (iconId ? icon(iconId) : '') + '<span>' + esc(label) + '</span></a>';
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-ext]');
    if (a && IS_NATIVE) { e.preventDefault(); window.location.href = a.getAttribute('href'); }
  });

  /* ---------- Thème et langue ---------- */
  function applyTheme() {
    var root = document.documentElement;
    if (state.theme === 'light' || state.theme === 'dark') root.setAttribute('data-theme', state.theme);
    else root.removeAttribute('data-theme');
  }
  function applyI18n() {
    document.documentElement.lang = state.lang;
    $all('[data-i18n]').forEach(function (el) { el.textContent = t(el.getAttribute('data-i18n')); });
    $all('[data-i18n-ph]').forEach(function (el) { el.setAttribute('placeholder', t(el.getAttribute('data-i18n-ph'))); });
    $all('[data-i18n-aria]').forEach(function (el) { el.setAttribute('aria-label', t(el.getAttribute('data-i18n-aria'))); });
    ['In', 'Out'].forEach(function (dir) {
      var z = $('.leaflet-control-zoom-' + dir.toLowerCase());
      if (z) { z.title = t('map.zoom' + dir); z.setAttribute('aria-label', z.title); }
    });
  }

  /* ---------- Données ---------- */
  function prepare(data) {
    var items = (data && data.items) || [];
    // Une seule date de référence par lot, sans cache au-delà de cette opération.
    var today = HAL.todayParis();
    items.forEach(function (it) {
      it._week = H.parse(it.oh);
      it.kind = KINDS.indexOf(it.kind) >= 0 ? it.kind : 'restaurant';
      it.halal = HAL.current(it, today);
      if (LEVELS.indexOf(it.halal) < 0) it.halal = 'non_verifie';
      it.cuisines = it.kind !== 'restaurant' ? [] : (it.cuisines && it.cuisines.length ? it.cuisines : ['autre']);
      it._s = norm([it.name, it.city, it.cp, it.addr, it.cuisineRaw, I18N.fr['kind.' + it.kind], (I18N.en || {})['kind.' + it.kind]].concat(it.cuisines.map(function (c) {
        return (I18N.fr['cuisine.' + c] || '') + ' ' + ((I18N.en || {})['cuisine.' + c] || '');
      })).join(' '));
    });
    return items;
  }
  function setData(data) {
    state.loaded = true;
    state.meta = data || null;
    state.items = prepare(data);
    state.byId = new Map(state.items.map(function (it) { return [it.id, it]; }));
    buildFilterSheet();
    applyFilters();
  }
  function newer(a, b) { return a && a.updated && (!b || !b.updated || a.updated > b.updated); }

  function loadData() {
    var boot = window.TayyibMapBoot;
    var localUrl = new URL(ROOT + 'data/restaurants.json', location.href).href;
    var pending = boot && boot.dataUrl === localUrl && boot.data ? boot.data :
      fetch(localUrl, { cache: 'no-cache' })
        .then(function (r) { return r.ok ? r.json() : null; })
        .catch(function () { return null; });
    return pending.then(function (local) {
        var data = local;
        if (IS_NATIVE) {
          var cached = store.get('remoteData', null);
          if (newer(cached, data)) data = cached;
        }
        setData(data);
        if (IS_NATIVE && configured(CFG.remoteDataUrl)) refreshRemote();
      });
  }
  function refreshRemote() {
    fetch(CFG.remoteDataUrl, { cache: 'no-cache' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (remote) {
        if (remote && remote.items && newer(remote, state.meta)) {
          store.set('remoteData', remote);
          setData(remote);
          toast(t('toast.dataUpdated'));
        }
      })
      .catch(function () { /* hors connexion : on garde la liste en mémoire */ });
  }

  /* ---------- Statut d'ouverture ---------- */
  function statusOf(it, now) {
    if (!it.oh) return { kind: 'unknown', text: t('status.unknown') };
    if (!it._week) return { kind: 'unknown', text: t('status.unparsed') };
    var s = H.status(it._week, now);
    if (!s) return { kind: 'unknown', text: t('status.unknown') };
    if (s.open) {
      if (s.allDay && it._week.every(function (d) { return d.length && d[0][0] === 0 && d[0][1] >= 1440; })) {
        return { kind: 'open', open: true, html: '<b>' + esc(t('status.open24')) + '</b>' };
      }
      var tail = s.until != null ? ' · ' + esc(t('status.closesAt', { t: H.fmt(s.until) })) : '';
      return { kind: 'open', open: true, html: '<b>' + esc(t('status.open')) + '</b>' + tail };
    }
    var nxt = '';
    if (s.next) {
      nxt = s.next.inDays === 0 ? t('status.opensAt', { t: H.fmt(s.next.min) })
        : t('status.opensDay', { d: s.next.inDays === 1 && state.lang === 'fr' ? 'demain' : s.next.inDays === 1 ? 'tomorrow' : t('day.' + s.next.day), t: H.fmt(s.next.min) });
    }
    return { kind: 'closed', open: false, html: '<b>' + esc(t('status.closed')) + '</b>' + (nxt ? ' · ' + esc(nxt) : '') };
  }
  function statusHtml(st) {
    return '<span class="status is-' + st.kind + '"><span>' + (st.html || esc(st.text)) + '</span></span>';
  }

  /* ---------- Filtres ---------- */
  function activeFilterCount() {
    var f = state.filters, n = f.cuisines.size + f.prices.size + f.deps.size + f.levels.size + f.kinds.size + f.fam.size;
    ['openNow', 'terrace', 'takeaway', 'delivery', 'reservation', 'wheelchair', 'favOnly'].forEach(function (k) { if (f[k]) n++; });
    if (f.alcohol !== 'any') n++;
    return n;
  }
  /* Familles : chaque équipement se filtre séparément ; un seul ne rend pas un lieu « adapté aux familles » */
  var FAMILY = ['chaiseHaute', 'menuEnfant', 'tableLanger', 'poussette', 'jeux', 'grandesTables', 'parking', 'calme', 'groupes', 'pmr'];
  function famOk(it, k) {
    var x = (it.family || {})[k], v = x && typeof x === 'object' ? x.v : x;
    if (k === 'pmr' && v == null) return it.wheelchair === 'yes';
    return k === 'calme' ? v === 'calme' : v === true;
  }
  function matches(it, f, q, now) {
    if (q && it._s.indexOf(q) < 0) return false;
    if (f.cuisines.size && !it.cuisines.some(function (c) { return f.cuisines.has(c); })) return false;
    if (f.prices.size && !f.prices.has(it.price)) return false;
    if (f.deps.size && !f.deps.has(it.dep)) return false;
    if (f.levels.size && !f.levels.has(it.halal)) return false;
    if (f.kinds.size && !f.kinds.has(it.kind)) return false;
    if (f.terrace && it.terrace !== true) return false;
    if (f.takeaway && it.takeaway !== true) return false;
    if (f.delivery && it.delivery !== true) return false;
    if (f.reservation && it.reservation !== true) return false;
    if (f.wheelchair && it.wheelchair !== 'yes') return false;
    if (f.fam.size && !Array.from(f.fam).every(function (k) { return famOk(it, k); })) return false;
    // noconf : sans alcool vérifié par Tayyib ou déclaré par le restaurateur ; no : toutes sources (OpenStreetMap compris)
    if (f.alcohol !== 'any') {
      var ai = HAL.alcohol(it);
      if (f.alcohol === 'noconf') { if (!(ai.value === false && (ai.nature === 'verifie' || ai.nature === 'declare'))) return false; }
      else if (f.alcohol === 'no' ? ai.value !== false : ai.value !== true) return false;
    }
    if (f.favOnly && !state.favs.has(it.id)) return false;
    if (f.zone && !(it.lat >= f.zone[0] && it.lat <= f.zone[2] && it.lon >= f.zone[1] && it.lon <= f.zone[3])) return false;
    if (f.openNow) { var s = H.status(it._week, now); if (!s || !s.open) return false; }
    return true;
  }
  function filterItems(f) {
    var q = norm(f.q), now = H.parisNow();
    return state.items.filter(function (it) { return matches(it, f, q, now); });
  }
  function applyFilters() {
    var res = filterItems(state.filters);
    var now = H.parisNow();
    if (state.userPos) res.forEach(function (it) { it._d = distance(state.userPos, it); });
    var collator = new Intl.Collator('fr', { sensitivity: 'base' });
    var byName = function (a, b) { return collator.compare(a.name, b.name); };
    var RANK = LEVELS;
    if (state.sort === 'distance' && state.userPos) res.sort(function (a, b) { return a._d - b._d; });
    else if (state.sort === 'price') {
      var pv = function (it) { var m = it.prixMoyen && typeof it.prixMoyen === 'object' ? it.prixMoyen : {}; var pm = m.date && (m.src || m.by === 'tayyib' || m.by === 'restaurateur') ? m.v : null; return typeof pm === 'number' ? pm : { lt15: 10, '15-30': 22, gt30: 40 }[it.price] || 999; };
      res.sort(function (a, b) { return pv(a) - pv(b) || byName(a, b); });
    } else if (state.sort === 'fresh') res.sort(function (a, b) { return String(b.verifie || b.menuDate || '').localeCompare(String(a.verifie || a.menuDate || '')) || byName(a, b); });
    else if (state.sort === 'halal') res.sort(function (a, b) { return RANK.indexOf(a.halal) - RANK.indexOf(b.halal) || byName(a, b); });
    else if (state.sort === 'open') {
      res.forEach(function (it) { var s = H.status(it._week, now); it._o = s ? (s.open ? 0 : 1) : 2; });
      res.sort(function (a, b) { return a._o - b._o || (state.userPos ? a._d - b._d : byName(a, b)); });
    } else res.sort(byName);
    state.results = res;
    state.shown = PAGE;
    syncChips();
    renderActive();
    writeUrl();
    renderList();
    renderMarkers();
  }

  function syncChips() {
    var f = state.filters;
    var map = { openNow: f.openNow, terrace: f.terrace, takeaway: f.takeaway, delivery: f.delivery,
      noAlcohol: f.alcohol === 'noconf', certified: f.levels.size === VERIFIED.length && VERIFIED.every(function (l) { return f.levels.has(l); }), favOnly: f.favOnly };
    $all('[data-chip]').forEach(function (b) { b.setAttribute('aria-pressed', map[b.getAttribute('data-chip')] ? 'true' : 'false'); });
    var n = activeFilterCount(), badge = $('#fCount');
    badge.hidden = n === 0;
    badge.textContent = n;
    $('#nearChip').classList.toggle('is-on', !!state.userPos);
  }
  /* Filtres actifs, chacun supprimable */
  function renderActive() {
    var f = state.filters, out = [];
    function add(label, fn) { out.push({ label: label, fn: fn }); }
    if (f.q) add('« ' + f.q + ' »', function () { f.q = ''; $('#q').value = ''; $('#qClear').hidden = true; });
    f.kinds.forEach(function (k) { add(t('kind.' + k), function () { f.kinds.delete(k); }); });
    f.cuisines.forEach(function (c) { add(t('cuisine.' + c), function () { f.cuisines.delete(c); }); });
    f.prices.forEach(function (p) { add(t('price.' + p), function () { f.prices.delete(p); }); });
    f.levels.forEach(function (l) { add(t('level.' + l), function () { f.levels.delete(l); }); });
    f.deps.forEach(function (d) { add(t('dep.' + d), function () { f.deps.delete(d); }); });
    f.fam.forEach(function (k) { add(t('fam.' + k), function () { f.fam.delete(k); }); });
    ['openNow', 'terrace', 'takeaway', 'delivery', 'reservation', 'wheelchair', 'favOnly'].forEach(function (k) {
      if (f[k]) add(t({ openNow: 'chip.open', favOnly: 'chip.favs' }[k] || 'attr.' + k), function () { f[k] = false; });
    });
    if (f.alcohol !== 'any') add(t('alcohol.' + f.alcohol), function () { f.alcohol = 'any'; });
    if (f.zone) add(t('map.zoneOn'), function () { f.zone = null; });
    var ul = $('#activeF');
    ul.hidden = !out.length;
    ul.innerHTML = out.map(function (o, i) {
      return '<li><span>' + esc(o.label) + '</span><button type="button" data-rm="' + i + '" aria-label="' + esc(t('filters.remove', { x: o.label })) + '">×</button></li>';
    }).join('') + (out.length > 1 ? '<li class="af-reset"><button type="button" data-rm="all">' + esc(t('filters.reset')) + '</button></li>' : '');
    ul._fns = out.map(function (o) { return o.fn; });
  }
  /* L'adresse de la page reflète les filtres : elle se partage telle quelle */
  function writeUrl() {
    if (IS_NATIVE || !history.replaceState || !state.urlRead) return;
    var f = state.filters, p = new URLSearchParams();
    if (f.q) p.set('q', f.q);
    if (f.openNow) p.set('ouvert', '1');
    if (f.cuisines.size) p.set('cuisine', Array.from(f.cuisines).join(','));
    if (f.prices.size) p.set('prix', Array.from(f.prices).join(','));
    if (f.levels.size) p.set('statut', Array.from(f.levels).join(','));
    if (f.kinds.size) p.set('type', Array.from(f.kinds).join(','));
    if (f.fam.size) p.set('famille', Array.from(f.fam).join(','));
    if (f.alcohol !== 'any') p.set('alcool', f.alcohol);
    if (state.sort !== 'name') p.set('tri', state.sort);
    var qs = p.toString();
    history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
  }
  function toggleChip(name) {
    var f = state.filters;
    if (name === 'noAlcohol') f.alcohol = f.alcohol === 'noconf' ? 'any' : 'noconf';
    else if (name === 'certified') {
      var on = f.levels.size === VERIFIED.length && VERIFIED.every(function (l) { return f.levels.has(l); });
      f.levels = on ? new Set() : new Set(VERIFIED);
    } else f[name] = !f[name];
    applyFilters();
  }

  /* ---------- Liste ---------- */
  function priceShort(it) { return it.price ? t('price.short.' + it.price) : ''; }
  function metaLine(it) {
    var parts = [it.kind !== 'restaurant' ? t('kind.' + it.kind) : it.cuisines.map(function (c) { return t('cuisine.' + c); }).slice(0, 2).join(', ')];
    if (it.price) parts.push(priceShort(it));
    var place = placeOf(it);
    parts.push(place);
    return parts.filter(Boolean).join(' · ');
  }
  function placeOf(it) {
    if (it.cp && /^75\d{3}$/.test(it.cp)) {
      var arr = it.cp === '75116' ? 16 : parseInt(it.cp.slice(3), 10);
      if (arr >= 1 && arr <= 20) return state.lang === 'fr' ? 'Paris ' + arr + (arr === 1 ? 'er' : 'e') : 'Paris ' + arr;
    }
    return it.city || t('dep.' + it.dep);
  }
  function tagsOf(it, today) {
    var out = [];
    var ah = HAL.allHalal(it, today, null);
    if (ah === 'verifie' || ah === 'declare') out.push(t('allHalal.' + ah));
    if (it.terrace) out.push(t('chip.terrace'));
    if (it.takeaway) out.push(t('chip.takeaway'));
    if (it.delivery) out.push(t('chip.delivery'));
    var al = HAL.alcohol(it);
    if (al.value === false && (al.nature === 'verifie' || al.nature === 'declare')) out.push(t('chip.noalcohol') + ' · ' + t('nature.' + al.nature));
    return out;
  }
  function rowHtml(it, now, today) {
    var fav = state.favs.has(it.id);
    var tags = tagsOf(it, today);
    return '<article class="row" data-id="' + esc(it.id) + '">' +
      '<button type="button" class="row-main" data-open="' + esc(it.id) + '">' +
        '<span class="row-top"><span class="row-name">' + esc(it.name) + '</span>' +
          (it._d != null && state.userPos ? '<span class="row-dist">' + fmtDist(it._d) + '</span>' : '') + '</span>' +
        '<span class="row-meta">' + esc(metaLine(it)) + '</span>' +
        '<span class="row-top">' + statusHtml(statusOf(it, now)) + '<span class="lvl lvl-' + it.halal + '">' + esc(t('level.' + it.halal)) + '</span></span>' +
        (tags.length ? '<ul class="tags">' + tags.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : '') +
      '</button>' +
      '<button type="button" class="fav" data-fav="' + esc(it.id) + '" aria-pressed="' + fav + '" aria-label="' + esc(t(fav ? 'aria.unfav' : 'aria.fav')) + '">' + icon('star') + '</button>' +
    '</article>';
  }
  function promoHtml() {
    if (!state.items.length) return '';
    if (!IS_NATIVE && IS_ANDROID && configured(CFG.apkUrl) && !store.get('hideInstall', false)) {
      return '<aside class="promo" data-promo="install"><h3>' + esc(t('promo.install.title')) + '</h3><p>' + esc(t('promo.install.text')) + '</p>' +
        extLink(CFG.apkUrl, t('promo.install.btn'), 'download', 'btn btn-saffron') +
        '<button type="button" class="promo-x" data-dismiss="hideInstall" aria-label="' + esc(t('promo.dismiss')) + '">' + icon('close') + '</button></aside>';
    }
    if (configured(CFG.paypalDonateUrl) && !store.get('hideDonate', false)) {
      return '<aside class="promo" data-promo="donate"><h3>' + esc(t('promo.donate.title')) + '</h3><p>' + esc(t('promo.donate.text')) + '</p>' +
        extLink(CFG.paypalDonateUrl, t('promo.donate.btn'), 'heart', 'btn btn-saffron') +
        '<button type="button" class="promo-x" data-dismiss="hideDonate" aria-label="' + esc(t('promo.dismiss')) + '">' + icon('close') + '</button></aside>';
    }
    return '';
  }
  // Publicité : seulement sur le site, configurée ET acceptée dans le bandeau de consentement (consent.js)
  function adsConsent() {
    var c = window.TayyibConsent && window.TayyibConsent.choice();
    return !!(c && c.ads === true);
  }
  function adsOn() { return !IS_NATIVE && CFG.ads && configured(CFG.ads.adsenseClient) && configured(CFG.ads.listSlot) && adsConsent(); }
  function adHtml() {
    return '<div class="ad-slot"><small>' + esc(t('ad.label')) + '</small><ins class="adsbygoogle" style="display:block" data-ad-client="' +
      esc(CFG.ads.adsenseClient) + '" data-ad-slot="' + esc(CFG.ads.listSlot) + '" data-ad-format="auto" data-full-width-responsive="true"></ins></div>';
  }
  function renderList() {
    var list = $('#list'), res = state.results, now = H.parisNow();
    $('#count').textContent = countLabel(res.length);
    $('#mapCount').textContent = countLabel(res.length);
    // Sur mobile, une liste invisible n'a pas à construire 40 fiches et leurs
    // états d'ouverture à chaque filtre. Les résultats restent intégralement en mémoire.
    if (state.view === 'map' && !window.matchMedia('(min-width: 960px)').matches) {
      if (list.firstChild) list.textContent = '';
      return;
    }
    if (!state.loaded) { list.innerHTML = '<div class="empty"><p>' + esc(t('list.loading')) + '</p></div>'; return; }
    if (!state.items.length) {
      list.innerHTML = '<div class="empty">' + icon('clock') + '<p>' + esc(t('empty.noData')) + '</p></div>';
      return;
    }
    if (!res.length) {
      list.innerHTML = '<div class="empty"><p>' + esc(t('empty.noResults')) + '</p><button type="button" class="btn btn-primary" data-reset>' + esc(t('empty.reset')) + '</button></div>';
      return;
    }
    var every = (CFG.ads && CFG.ads.every) || 12, html = [promoHtml()], ads = adsOn();
    var today = HAL.todayParis();
    res.slice(0, state.shown).forEach(function (it, i) {
      html.push(rowHtml(it, now, today));
      if (ads && (i + 1) % every === 0) html.push(adHtml());
    });
    if (res.length > state.shown) html.push('<button type="button" class="more" data-more>' + esc(t('list.more')) + ' (' + (res.length - state.shown) + ')</button>');
    list.innerHTML = html.join('');
    if (ads) loadAds();
  }
  function loadAds() {
    // consent.js a peut-être déjà chargé le script après « Accepter » : jamais deux fois
    if (!state.adsLoaded && document.querySelector('script[src*="adsbygoogle.js"]')) state.adsLoaded = true;
    if (!state.adsLoaded) {
      var s = document.createElement('script');
      s.async = true;
      s.crossOrigin = 'anonymous';
      s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + encodeURIComponent(CFG.ads.adsenseClient);
      document.head.appendChild(s);
      state.adsLoaded = true;
    }
    $all('ins.adsbygoogle:not([data-adsbygoogle-status])').forEach(function () {
      try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch (e) { /* bloqueur de pub */ }
    });
  }

  /* ---------- Carte ---------- */
  var leafletReady = false;
  function hasLeaflet() { return leafletReady && typeof window.L !== 'undefined' && window.L.map; }
  // Deux étapes : le fond de carte démarre dès Leaflet + son CSS ; les marqueurs
  // groupés arrivent dès que le plugin est prêt, sans bloquer la première tuile.
  var leafletPromise = null, clusterPromise = null;
  function loadLeaflet() {
    if (leafletPromise) return leafletPromise;
    function css(href) {
      return new Promise(function (ok, ko) {
        var l = document.createElement('link');
        l.rel = 'stylesheet'; l.href = href; l.onload = ok; l.onerror = ko;
        document.head.appendChild(l);
      });
    }
    function js(src) {
      return new Promise(function (ok, ko) {
        var t = document.createElement('script');
        t.src = src; t.onload = ok; t.onerror = ko;
        document.body.appendChild(t);
      });
    }
    // Le démarrage HTML fournit une promesse partagée JS + CSS ; en vue liste
    // mobile elle n'est créée qu'au moment où la carte devient visible.
    var boot = window.TayyibMapBoot;
    var core = boot && boot.loadCore ? boot.loadCore() :
      Promise.all([typeof window.L !== 'undefined' && window.L.map ?
        Promise.resolve() : js(ROOT + 'vendor/leaflet.js'), css(ROOT + 'vendor/leaflet.css')]);
    var clusterStyle = css(ROOT + 'vendor/MarkerCluster.css');
    // Le préchargement du plugin peut commencer en parallèle, mais son exécution
    // doit impérativement suivre Leaflet. Utile aussi lors d'un passage liste → carte.
    var plugin = document.createElement('link');
    plugin.rel = 'preload'; plugin.as = 'script';
    plugin.setAttribute('fetchpriority', 'low'); // priorité au fond de carte, le plugin reste préchargé
    plugin.href = ROOT + 'vendor/leaflet.markercluster.js';
    if (!document.querySelector('link[rel="preload"][as="script"][href="' + ROOT + 'vendor/leaflet.markercluster.js"]')) {
      document.head.appendChild(plugin);
    }
    leafletPromise = core.then(function () {
      if (!window.L || !window.L.map) throw new Error('Leaflet indisponible');
      leafletReady = true;
    });
    clusterPromise = Promise.all([core, clusterStyle]).then(function () {
      if (window.L && window.L.markerClusterGroup) return true;
      return js(ROOT + 'vendor/leaflet.markercluster.js').then(function () {
        return !!(window.L && window.L.markerClusterGroup);
      });
    }).catch(function () { return false; }); // repli : marqueurs non groupés
    return leafletPromise;
  }
  function mapFailed(msg) {
    var el = $('#mapFail'); el.textContent = msg; el.hidden = false;
  }
  function initMap() {
    if (state.map) return;
    // visibility:hidden conserve offsetWidth : vérifier aussi la vue réelle.
    if (state.view !== 'map' && !window.matchMedia('(min-width: 960px)').matches) return;
    if (!hasLeaflet()) {
      loadLeaflet().then(initMap, function () {
        mapFailed(t('map.fail'));
        if (!window.matchMedia('(min-width: 960px)').matches) {
          setView('list'); toast(t('map.fail'));
        }
      });
      return;
    }
    var mapEl = $('#map');
    if (!mapEl.offsetWidth) return;
    var tiles = CFG.tiles || {};
    // Une tuile chargée est affichée immédiatement : pas d'attente de fondu
    // lors du premier affichage (ni lors des déplacements). Le zoom reste actif.
    var map = L.map(mapEl, { zoomControl: false, attributionControl: true, fadeAnimation: false }).setView([48.8566, 2.3522], 12);
    map.attributionControl.setPrefix('');
    L.control.zoom({ position: 'bottomright', zoomInTitle: t('map.zoomIn'), zoomOutTitle: t('map.zoomOut') }).addTo(map);
    var tileErrors = 0;
    L.tileLayer(tiles.url || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: tiles.maxZoom || 19, attribution: tiles.attribution || '&copy; OpenStreetMap'
    }).on('tileerror', function () { if (++tileErrors === 6) mapFailed(t('map.tiles')); }).addTo(map);
    // « Rechercher dans cette zone » apparaît quand la personne déplace la carte
    map.on('dragend zoomend', function (e) { if (state.mapReady && !state.programMove) $('#zoneBtn').hidden = false; state.programMove = false; });
    setTimeout(function () { state.mapReady = true; }, 800);
    state.map = map;
    clusterPromise.then(function (grouped) {
      state.cluster = grouped && L.markerClusterGroup ? L.markerClusterGroup({
        showCoverageOnHover: false, maxClusterRadius: 76,
        chunkedLoading: true, spiderfyOnMaxZoom: true,
        iconCreateFunction: function (c) {
          var n = c.getChildCount(), size = n < 10 ? 36 : n < 100 ? 42 : 46;
          var name = t('map.cluster', { n: n });
          c.options.title = name;
          var ico = L.divIcon({ html: '<span aria-hidden="true">' + n + '</span>', className: 'cluster', iconSize: [size, size] });
          var create = ico.createIcon;
          ico.createIcon = function (oldIcon) {
            var el = create.call(this, oldIcon);
            el.setAttribute('aria-label', name);
            return el;
          };
          return ico;
        }
      }) : L.layerGroup();
      map.addLayer(state.cluster);
      // Les données et filtres ont pu changer durant le téléchargement du plugin :
      // utiliser les résultats actuels, jamais un instantané périmé.
      renderMarkers();
    });
    if (state.userPos) showMe();
  }
  function pinIcon(it) {
    // Couleur : or = halal vérifié par Tayyib, terre = commerce (boucherie, boulangerie, traiteur), vert = restaurant
    var cls = VERIFIED.indexOf(it.halal) >= 0 ? 'pin-verified' : (it.kind !== 'restaurant' ? 'pin-shop' : 'pin-resto');
    var fav = state.favs.has(it.id), key = cls + (fav ? '-f' : '');
    if (!state.iconCache[key]) {
      state.iconCache[key] = L.divIcon({ className: 'pin ' + cls + (fav ? ' is-fav' : ''), iconSize: [28, 28] });
    }
    return state.iconCache[key];
  }
  function renderMarkers() {
    if (!state.map || !state.cluster) return;
    state.cluster.clearLayers();
    var markers = state.results.map(function (it) {
      var m = L.marker([it.lat, it.lon], { icon: pinIcon(it), title: it.name, keyboard: true, riseOnHover: true });
      m.on('add', function () {
        var el = m.getElement(); if (el) el.setAttribute('aria-label', it.name);
      });
      m.on('click', function () { openDetail(it.id); });
      return m;
    });
    if (state.cluster.addLayers) state.cluster.addLayers(markers);
    else markers.forEach(function (m) { state.cluster.addLayer(m); });
  }
  function showMe() {
    if (!state.map || !state.userPos) return;
    var ll = [state.userPos.lat, state.userPos.lon];
    if (!state.meMarker) {
      state.meMarker = L.marker(ll, { icon: L.divIcon({ className: 'me-dot', iconSize: [18, 18] }), title: t('geo.you'), interactive: false, zIndexOffset: 1000 }).addTo(state.map);
    } else state.meMarker.setLatLng(ll);
    state.map.setView(ll, 15);
  }

  /* ---------- Autour de moi ---------- */
  function locate() {
    if (!navigator.geolocation) { toast(t('toast.noGeo')); return; }
    toast(t('toast.locating'));
    navigator.geolocation.getCurrentPosition(function (p) {
      state.userPos = { lat: p.coords.latitude, lon: p.coords.longitude };
      state.sort = 'distance';
      var sel = $('#sort');
      sel.querySelector('option[value="distance"]').disabled = false;
      sel.value = 'distance';
      $('#toast').hidden = true;
      applyFilters();
      showMe();
    }, function () { toast(t('toast.noGeo')); }, { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 });
  }

  /* ---------- Favoris ---------- */
  function toggleFav(id) {
    var added = !state.favs.has(id);
    if (added) state.favs.add(id); else state.favs.delete(id);
    var ok = store.set('favs', Array.from(state.favs));
    toast(t(added ? 'toast.favAdded' : 'toast.favRemoved') + (ok ? '' : (state.lang === 'fr' && store.why ? ' ' + store.why() : t('toast.notPersisted'))));
    $all('[data-fav="' + CSS.escape(id) + '"]').forEach(function (b) {
      var on = state.favs.has(id);
      b.setAttribute('aria-pressed', on);
      b.setAttribute('aria-label', t(on ? 'aria.unfav' : 'aria.fav'));
    });
    if (state.filters.favOnly) applyFilters(); else renderMarkers();
  }

  /* ---------- Fiche restaurant ---------- */
  function yn(v) {
    if (v === true) return { cls: 'v-yes', txt: t('val.yes') };
    if (v === false) return { cls: 'v-no', txt: t('val.no') };
    if (v === 'yes') return { cls: 'v-yes', txt: t('val.yes') };
    if (v === 'limited') return { cls: 'v-limited', txt: t('val.limited') };
    if (v === 'no') return { cls: 'v-no', txt: t('val.no') };
    return { cls: 'v-unknown', txt: t('val.unknown') };
  }
  function weekHtml(it, now) {
    if (!it._week) {
      return it.oh ? '<p class="hint">' + esc(t('hours.raw', { v: it.oh })) + '</p>' : '<p class="hint">' + esc(t('status.unknown')) + '</p>';
    }
    var rows = [];
    for (var d = 0; d < 7; d++) {
      var spans = it._week[d].slice().sort(function (a, b) { return a[0] - b[0]; });
      var txt = spans.length ? spans.map(function (s) {
        return s[0] === 0 && s[1] >= 1440 ? '24 h/24' : H.fmt(s[0]) + '–' + H.fmt(s[1]);
      }).join(', ') : t('hours.closed');
      rows.push('<tr' + (d === now.day ? ' class="is-today"' : '') + '><td>' + esc(t('day.' + d)) + '</td><td>' + esc(txt) + '</td></tr>');
    }
    return '<table class="week"><tbody>' + rows.join('') + '</tbody></table>';
  }
  function addressOf(it) {
    var a = [it.addr, [it.cp, it.city].filter(Boolean).join(' ')].filter(Boolean).join(', ');
    return a || t('dep.' + it.dep);
  }
  function reportUrl(it) {
    if (configured(CFG.suggestFormUrl)) return CFG.suggestFormUrl;
    if (configured(CFG.contactEmail)) {
      return 'mailto:' + CFG.contactEmail + '?subject=' + encodeURIComponent('Tayyib : ' + (it ? it.name + ' (' + it.id + ')' : 'nouveau restaurant'));
    }
    return '';
  }
  function openDetail(id) {
    var it = state.byId.get(id);
    if (!it) return;
    var now = H.parisNow(), fav = state.favs.has(it.id), st = statusOf(it, now);
    var addr = addressOf(it);
    var q = encodeURIComponent(it.name + ', ' + addr);
    var routeUrl = 'https://www.google.com/maps/dir/?api=1&destination=' + it.lat + ',' + it.lon;
    var googleUrl = 'https://www.google.com/maps/search/?api=1&query=' + q;
    var levelHelp = t('level.' + it.halal + '.help', { body: it.certBody ? ' (' + it.certBody + ')' : '' });
    if (VERIFIED.indexOf(it.halal) >= 0 && it.verifie) levelHelp += ' ' + t('level.verifiedOn', { d: fmtDate(it.verifie) });
    if (it.halal === 'partiel' && it.partielNote) levelHelp += ' ' + it.partielNote;
    if (it.halalExpired) levelHelp += ' ' + t('level.expired');
    if (it.cert && it.halal !== 'certification') levelHelp += ' ' + t('level.certOsm', { cert: it.cert });
    var price = it.price ? t('price.' + it.price) + ' ' + t('price.perPerson') + (it.priceEst ? ' (' + t('price.est') + ')' : '') : t('price.unknown');
    var attrs = [
      ['attr.terrace', yn(it.terrace)], ['attr.takeaway', yn(it.takeaway)], ['attr.delivery', yn(it.delivery)],
      ['attr.reservation', yn(it.reservation)], ['attr.wheelchair', yn(it.wheelchair)], ['attr.alcohol', yn(it.alcohol)]
    ];
    var report = reportUrl(it);
    var actions = [
      extLink(routeUrl, t('detail.route'), 'route', 'act act-primary'),
      it.phone ? '<a class="act" href="tel:' + esc(it.phone.replace(/[^+\d]/g, '')) + '" data-ext>' + icon('phone') + '<span>' + esc(t('detail.call')) + '</span></a>' : '',
      it.website ? extLink(it.website, t('detail.website'), 'globe') : '',
      extLink(googleUrl, t('detail.google'), 'google'),
      '<button type="button" class="act" data-share="' + esc(it.id) + '">' + icon('share') + '<span>' + esc(t('detail.share')) + '</span></button>',
      '<button type="button" class="act" data-fav="' + esc(it.id) + '" aria-pressed="' + fav + '" aria-label="' + esc(t(fav ? 'aria.unfav' : 'aria.fav')) + '">' + icon('star') + '<span>' + esc(t('detail.fav')) + '</span></button>'
    ].join('');

    var dlg = $('#detail');
    dlg.innerHTML =
      '<div class="sheet-head"><h2 class="sheet-title">' + esc(it.name) + '</h2>' +
        '<button type="button" class="icon-btn" data-close aria-label="' + esc(t('aria.close')) + '">' + icon('close') + '</button></div>' +
      '<div class="sheet-body">' +
        '<div class="sec"><div class="d-sub">' + esc(it.kind !== 'restaurant' ? t('kind.' + it.kind) : it.cuisines.map(function (c) { return t('cuisine.' + c); }).join(', ')) +
          (it._d != null && state.userPos ? ' · ' + fmtDist(it._d) : '') + '</div>' +
          (it.note ? '<p class="d-note">' + esc(it.note) + '</p>' : '') +
          statusHtml(st) +
          '<p class="addr">' + icon('pin') + '<span>' + esc(addr) + '</span></p></div>' +
        '<div class="d-actions">' + actions + '</div>' +
        (configured(CFG.googlePlacesKey) ? '<div class="google" id="gRating">' + esc(t('detail.googleLoading')) + '</div>' : '') +
        '<div class="sec"><h3>' + esc(t('detail.halal')) + '</h3><div class="halal-box"><span class="lvl lvl-' + it.halal + '">' + esc(t('level.' + it.halal)) + '</span>' +
          (function () { var ah = HAL.allHalal(it, HAL.todayParis(), null); return ah ? '<strong>' + esc(t('allHalal.' + ah)) + '</strong>' : ''; })() + '<p>' + esc(levelHelp) + '</p>' +
          (it.src ? '<p>' + esc(t('detail.src')) + ' ' + (safeUrl(it.src) ? extLink(it.src, it.srcName || it.src, null, 'src-link') : esc(it.src)) + '</p>' : '') +
          '<p>' + esc(it.recensementDate ? t('detail.censusDate', { d: fmtDate(it.recensementDate) }) : t('detail.censusUnknown')) + '</p>' +
          (it.recensementNote ? '<p>' + esc(it.recensementNote) + '</p>' : '') +
          (it.page ? '<p>' + (IS_NATIVE ? (configured(CFG.siteUrl) ? extLink(CFG.siteUrl + it.page + '#passeport', t('detail.passport'), null, 'src-link') : '')
            : '<a class="src-link" href="' + esc(ROOT + it.page) + '#passeport">' + esc(t('detail.passport')) + '</a>') + '</p>' : '') + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('detail.info')) + '</h3><dl class="attrs">' +
          '<div><dt>' + esc(t('detail.price')) + '</dt><dd class="' + (it.price ? '' : 'v-unknown') + '">' + esc(price) + '</dd></div>' +
          attrs.map(function (a) { return '<div><dt>' + esc(t(a[0])) + '</dt><dd class="' + a[1].cls + '">' + esc(a[1].txt) + '</dd></div>'; }).join('') +
        '</dl></div>' +
        '<div class="sec"><h3>' + esc(t('detail.hours')) + '</h3>' + weekHtml(it, now) + '</div>' +
        '<div class="src">' + (it.manual ? '<span>' + esc(t('detail.manual')) + '</span>' : '<span>' + esc(t('detail.source')) + '</span>' +
          (it.osm ? extLink('https://www.openstreetmap.org/' + it.osm, t('detail.edit'), null, 'src-link') : '')) +
          (report ? (report.indexOf('mailto:') === 0
            ? '<a href="' + esc(report) + '" data-ext>' + esc(t('detail.report')) + '</a>'
            : extLink(report, t('detail.report'), null, 'src-link')) : '') +
        '</div>' +
      '</div>';
    if (!dlg.open) openSheet(dlg, '#r-' + it.id);
    dlg.querySelector('.sheet-body').scrollTop = 0;
    if (configured(CFG.googlePlacesKey)) loadGoogle(it);
  }

  var googleCache = new Map();
  function loadGoogle(it) {
    var box = function () { return document.getElementById('gRating'); };
    var show = function (g) {
      var el = box();
      if (!el) return;
      if (!g || g.rating == null) { el.hidden = true; return; }
      var full = Math.round(g.rating);
      el.innerHTML = '<span class="stars" aria-hidden="true">' + '★★★★★'.slice(0, full) + '☆☆☆☆☆'.slice(0, 5 - full) + '</span><span>' +
        esc(t('detail.googleRating', { r: g.rating.toLocaleString(state.lang === 'fr' ? 'fr-FR' : 'en-GB'), n: (g.count || 0).toLocaleString(state.lang === 'fr' ? 'fr-FR' : 'en-GB') })) + '</span>';
    };
    if (googleCache.has(it.id)) { show(googleCache.get(it.id)); return; }
    fetch('https://places.googleapis.com/v1/places:searchText', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Goog-Api-Key': CFG.googlePlacesKey, 'X-Goog-FieldMask': 'places.rating,places.userRatingCount' },
      body: JSON.stringify({ textQuery: it.name + ', ' + addressOf(it), maxResultCount: 1,
        locationBias: { circle: { center: { latitude: it.lat, longitude: it.lon }, radius: 200 } } })
    }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      var p = j && j.places && j.places[0];
      var g = p ? { rating: p.rating, count: p.userRatingCount } : null;
      googleCache.set(it.id, g);
      show(g);
    }).catch(function () { show(null); });
  }

  function share(id) {
    var it = state.byId.get(id);
    var base = configured(CFG.siteUrl) ? CFG.siteUrl : location.href.split('#')[0];
    // Adresse de la page du restaurant (lisible par Google) quand elle existe, sinon la fiche dans l'appli
    var url = it && it.page ? base + it.page : base + '#r-' + id;
    if (navigator.share && !IS_NATIVE) {
      navigator.share({ title: it ? it.name : 'Tayyib', text: it ? it.name + ' — Tayyib' : 'Tayyib', url: url }).catch(function () {});
      return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(function () { toast(t('toast.copied')); }, function () { toast(url); });
    } else toast(url);
  }

  function openSheet(dlg, hash) {
    dlg.showModal();
    dlg.focus();
    try { history.pushState({ sheet: dlg.id }, '', hash || (location.pathname + location.search)); } catch (e) { /* ignore */ }
  }

  /* ---------- Feuille des filtres ---------- */
  function optBtn(group, value, label, count) {
    return '<button type="button" class="opt" data-g="' + group + '" data-v="' + esc(value) + '" aria-pressed="false">' + esc(label) +
      (count != null ? ' <small>' + count + '</small>' : '') + '</button>';
  }
  function switchRow(key, label) {
    return '<label class="switch"><span>' + esc(label) + '</span><input type="checkbox" id="sw-' + key + '" data-sw="' + key + '"></label>';
  }
  function buildFilterSheet() {
    var counts = {};
    state.items.forEach(function (it) { it.cuisines.forEach(function (c) { counts[c] = (counts[c] || 0) + 1; }); });
    var cuisines = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a]; });
    var kindCounts = {};
    state.items.forEach(function (it) { kindCounts[it.kind] = (kindCounts[it.kind] || 0) + 1; });
    var dishes = cuisines.filter(function (c) { return DISH_KEYS.indexOf(c) >= 0; });
    var worlds = cuisines.filter(function (c) { return DISH_KEYS.indexOf(c) < 0; });
    var depCounts = {}, levelCounts = {}, priceCounts = {};
    state.items.forEach(function (it) {
      depCounts[it.dep] = (depCounts[it.dep] || 0) + 1;
      levelCounts[it.halal] = (levelCounts[it.halal] || 0) + 1;
      if (it.price) priceCounts[it.price] = (priceCounts[it.price] || 0) + 1;
    });
    var dlg = $('#filters');
    dlg.innerHTML =
      '<div class="sheet-head"><h2 class="sheet-title">' + esc(t('filters.title')) + '</h2>' +
        '<button type="button" class="icon-btn" data-close aria-label="' + esc(t('aria.close')) + '">' + icon('close') + '</button></div>' +
      '<div class="sheet-body">' +
        '<div class="sec"><div class="switches">' + switchRow('openNow', t('filters.openNow')) + switchRow('favOnly', t('filters.favs')) + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('filters.kind')) + '</h3><div class="opts">' +
          KINDS.filter(function (k) { return kindCounts[k]; }).map(function (k) { return optBtn('kinds', k, t('kind.' + k), kindCounts[k]); }).join('') + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('filters.dish')) + '</h3><div class="opts">' +
          dishes.map(function (c) { return optBtn('cuisines', c, t('cuisine.' + c), counts[c]); }).join('') + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('filters.cuisine')) + '</h3><div class="opts">' +
          worlds.map(function (c) { return optBtn('cuisines', c, t('cuisine.' + c), counts[c]); }).join('') + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('filters.price')) + '</h3><div class="opts">' +
          PRICES.map(function (p) { return optBtn('prices', p, t('price.' + p), priceCounts[p] || 0); }).join('') + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('filters.services')) + '</h3><div class="switches">' +
          switchRow('terrace', t('attr.terrace')) + switchRow('takeaway', t('attr.takeaway')) + switchRow('delivery', t('attr.delivery')) +
          switchRow('reservation', t('attr.reservation')) + switchRow('wheelchair', t('attr.wheelchair')) + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('filters.family')) + '</h3><p class="hint">' + esc(t('filters.familyHint')) + '</p><div class="opts">' +
          FAMILY.map(function (k) { return optBtn('fam', k, t('fam.' + k), state.items.filter(function (it) { return famOk(it, k); }).length); }).join('') + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('filters.alcohol')) + '</h3><div class="radios" role="radiogroup">' +
          ['any', 'noconf', 'no', 'yes'].map(function (v) {
            return '<label><input type="radio" name="alcohol" id="alc-' + v + '" value="' + v + '"><span>' + esc(t('alcohol.' + v)) + '</span></label>';
          }).join('') + '</div><p class="hint">' + esc(t('filters.alcoholHint')) + '</p></div>' +
        '<div class="sec"><h3>' + esc(t('filters.level')) + '</h3><div class="opts">' +
          LEVELS.map(function (l) { return optBtn('levels', l, t('level.' + l), levelCounts[l] || 0); }).join('') + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('filters.dep')) + '</h3><div class="opts">' +
          DEPS.map(function (d) { return optBtn('deps', d, d + ' · ' + t('dep.' + d), depCounts[d] || 0); }).join('') + '</div></div>' +
      '</div>' +
      '<div class="sheet-foot"><button type="button" class="btn" data-freset>' + esc(t('filters.reset')) + '</button>' +
        '<button type="button" class="btn btn-primary" data-fapply></button></div>';
  }
  var draft = null;
  function cloneFilters(f) {
    var c = {};
    Object.keys(f).forEach(function (k) { c[k] = f[k] instanceof Set ? new Set(f[k]) : f[k]; });
    return c;
  }
  function syncFilterSheet() {
    var dlg = $('#filters');
    $all('.opt', dlg).forEach(function (b) { b.setAttribute('aria-pressed', draft[b.getAttribute('data-g')].has(b.getAttribute('data-v'))); });
    $all('[data-sw]', dlg).forEach(function (c) { c.checked = !!draft[c.getAttribute('data-sw')]; });
    $all('input[name="alcohol"]', dlg).forEach(function (r) { r.checked = r.value === draft.alcohol; });
    var n = filterItems(draft).length;
    $('[data-fapply]', dlg).textContent = n === 0 ? t('count.zero') : t('filters.show', { n: countLabel(n) });
  }
  function openFilters() {
    draft = cloneFilters(state.filters);
    var dlg = $('#filters');
    syncFilterSheet();
    openSheet(dlg);
  }

  /* ---------- Menu ---------- */
  function renderMenu() {
    var dlg = $('#menu');
    var updated = state.meta && state.meta.updated ? t('menu.dataText', { d: fmtDate(state.meta.updated) }) : t('menu.dataNone');
    var report = reportUrl(null);
    var install = '';
    if (!IS_NATIVE) {
      var parts = [];
      if (configured(CFG.apkUrl)) parts.push(extLink(CFG.apkUrl, t('menu.installApk'), 'download', 'btn btn-primary'));
      if (state.installEvt) parts.push('<button type="button" class="btn" data-pwa>' + icon('plus') + '<span>' + esc(t('menu.installPwa')) + '</span></button>');
      if (parts.length) install = '<div class="sec"><h3>' + esc(t('menu.install')) + '</h3><div class="copy-row">' + parts.join('') + '</div></div>';
    }
    dlg.innerHTML =
      '<div class="menu-hero"><img class="menu-wordmark" src="' + ROOT + 'icons/brand-wordmark.svg" alt="Tayyib" width="108" height="36"><span>' + esc(t('app.tagline')) + '</span>' +
        '<button type="button" class="icon-btn" data-close aria-label="' + esc(t('aria.close')) + '">' + icon('close') + '</button></div>' +
      '<div class="sheet-body">' +
        (configured(CFG.paypalDonateUrl) ? '<div class="sec"><h3>' + esc(t('menu.donate')) + '</h3><p>' + esc(t('menu.donateText')) + '</p>' +
          '<div>' + extLink(CFG.paypalDonateUrl, t('menu.donateBtn'), 'heart', 'btn btn-saffron') + '</div></div>' : '') +
        install +
        '<div class="sec"><h3>' + esc(t('menu.suggest')) + '</h3><p>' + esc(t('menu.suggestText')) + '</p>' +
          (report ? (report.indexOf('mailto:') === 0
            ? '<div class="copy-row"><code>' + esc(CFG.contactEmail) + '</code><button type="button" class="btn" data-copy="' + esc(CFG.contactEmail) + '">' + esc(t('copy')) + '</button></div>'
            : '<div>' + extLink(report, t('menu.suggestBtn'), 'plus', 'btn') + '</div>') : '') + '</div>' +
        '<div class="sec"><h3>' + esc(t('menu.prefs')) + '</h3>' +
          '<p class="hint">' + esc(t('menu.language')) + '</p><div class="radios">' +
            [['fr', 'Français'], ['en', 'English']].map(function (l) {
              return '<label><input type="radio" name="lang" id="lang-' + l[0] + '" value="' + l[0] + '"' + (state.lang === l[0] ? ' checked' : '') + '><span>' + l[1] + '</span></label>';
            }).join('') + '</div>' +
          '<p class="hint">' + esc(t('menu.theme')) + '</p><div class="radios">' +
            ['auto', 'light', 'dark'].map(function (v) {
              return '<label><input type="radio" name="theme" id="theme-' + v + '" value="' + v + '"' + (state.theme === v ? ' checked' : '') + '><span>' + esc(t('theme.' + v)) + '</span></label>';
            }).join('') + '</div></div>' +
        '<div class="sec"><h3>' + esc(t('menu.data')) + '</h3><p>' + esc(updated) + '</p><p class="hint">' + esc(t('menu.license')) + '</p></div>' +
        '<div class="legal-links">' + extLink(siteBase() + 'halal/', t('menu.browse'), null, 'src-link') +
          extLink(siteBase() + 'mentions-legales.html', t('menu.legal'), null, 'src-link') +
          extLink(siteBase() + 'confidentialite.html', t('menu.privacy'), null, 'src-link') +
          // Retrait du consentement aussi simple que l'acceptation : accessible depuis la carte
          (!IS_NATIVE && CFG.ads && configured(CFG.ads.adsenseClient) ? '<button type="button" class="src-link linkbtn" data-consent-open>' + esc(t('menu.cookies')) + '</button>' : '') + '</div>' +
      '</div>';
  }
  function siteBase() { return IS_NATIVE && configured(CFG.siteUrl) ? CFG.siteUrl : ''; }

  /* ---------- Vue carte / liste ---------- */
  function setView(v, auto) {
    state.view = v;
    if (!auto) store.set('view', v);
    $('#panes').setAttribute('data-view', v);
    $('#viewMap').setAttribute('aria-pressed', v === 'map');
    $('#viewList').setAttribute('aria-pressed', v === 'list');
    if (state.loaded) renderList();
    if (v === 'map' || window.matchMedia('(min-width: 960px)').matches) {
      requestAnimationFrame(function () { initMap(); if (state.map) state.map.invalidateSize(); });
    }
  }

  /* ---------- Événements ---------- */
  function bind() {
    $('#activeF').addEventListener('click', function (e) {
      var b = e.target.closest('[data-rm]'); if (!b) return;
      var ul = $('#activeF');
      if (b.getAttribute('data-rm') === 'all') { state.filters = defaultFilters(); $('#q').value = ''; $('#qClear').hidden = true; }
      else ul._fns[+b.getAttribute('data-rm')]();
      applyFilters();
    });
    $('#zoneBtn').addEventListener('click', function () {
      if (!state.map) return;
      var b = state.map.getBounds();
      state.filters.zone = [b.getSouth(), b.getWest(), b.getNorth(), b.getEast()];
      $('#zoneBtn').hidden = true;
      state.programMove = true;
      applyFilters();
    });
    var q = $('#q'), qClear = $('#qClear');
    var onSearch = debounce(function () { state.filters.q = q.value; applyFilters(); }, 140);
    q.addEventListener('input', function () { qClear.hidden = !q.value; onSearch(); });
    q.addEventListener('keydown', function (e) { if (e.key === 'Enter') { q.blur(); if (state.view === 'map' && !window.matchMedia('(min-width: 960px)').matches) setView('list'); } });
    qClear.addEventListener('click', function () { q.value = ''; qClear.hidden = true; state.filters.q = ''; applyFilters(); q.focus(); });

    $('#viewMap').addEventListener('click', function () { setView('map'); });
    $('#viewList').addEventListener('click', function () { setView('list'); });
    $('#filtersBtn').addEventListener('click', openFilters);
    $('#menuBtn').addEventListener('click', function () { renderMenu(); openSheet($('#menu')); });
    $('#nearChip').addEventListener('click', locate);
    $('#mapLocate').addEventListener('click', locate);
    $('#sort').addEventListener('change', function (e) { state.sort = e.target.value; applyFilters(); $('#listPane').scrollTop = 0; });
    $('#chips').addEventListener('click', function (e) {
      var b = e.target.closest('[data-chip]');
      if (b) toggleChip(b.getAttribute('data-chip'));
    });

    document.addEventListener('click', function (e) {
      var el = e.target.closest('[data-open],[data-fav],[data-more],[data-reset],[data-dismiss],[data-share],[data-close],[data-copy],[data-pwa]');
      if (!el) return;
      if (el.hasAttribute('data-open')) openDetail(el.getAttribute('data-open'));
      else if (el.hasAttribute('data-fav')) toggleFav(el.getAttribute('data-fav'));
      else if (el.hasAttribute('data-more')) { state.shown += PAGE * 2; renderList(); }
      else if (el.hasAttribute('data-reset')) { state.filters = defaultFilters(); q.value = ''; qClear.hidden = true; applyFilters(); }
      else if (el.hasAttribute('data-dismiss')) { store.set(el.getAttribute('data-dismiss'), true); renderList(); }
      else if (el.hasAttribute('data-share')) share(el.getAttribute('data-share'));
      else if (el.hasAttribute('data-close')) { var d = el.closest('dialog'); if (d) d.close(); }
      else if (el.hasAttribute('data-copy')) {
        var txt = el.getAttribute('data-copy');
        if (navigator.clipboard) navigator.clipboard.writeText(txt).then(function () { toast(t('toast.copied')); }, function () {});
      } else if (el.hasAttribute('data-pwa') && state.installEvt) {
        state.installEvt.prompt();
        state.installEvt = null;
        $('#menu').close();
      }
    });

    // Fermer une feuille en touchant le fond
    $all('dialog.sheet').forEach(function (d) {
      d.addEventListener('click', function (e) { if (e.target === d) d.close(); });
    });
    // Bouton retour du téléphone : ferme la feuille ouverte au lieu de quitter l'appli
    $all('dialog.sheet').forEach(function (d) {
      d.addEventListener('close', function () {
        if (!d._popping && history.state && history.state.sheet === d.id) { try { history.back(); } catch (e) { /* ignore */ } }
        d._popping = false;
      });
    });
    window.addEventListener('popstate', function () {
      $all('dialog.sheet[open]').forEach(function (d) { d._popping = true; d.close(); });
    });

    // Feuille des filtres : brouillon appliqué au clic sur « Voir »
    var fd = $('#filters');
    fd.addEventListener('click', function (e) {
      var o = e.target.closest('.opt');
      if (o) {
        var set = draft[o.getAttribute('data-g')], v = o.getAttribute('data-v');
        if (set.has(v)) set.delete(v); else set.add(v);
        syncFilterSheet();
      } else if (e.target.closest('[data-freset]')) {
        var keep = draft.q; draft = defaultFilters(); draft.q = keep; syncFilterSheet();
      } else if (e.target.closest('[data-fapply]')) {
        state.filters = draft; fd.close(); applyFilters();
      }
    });
    fd.addEventListener('change', function (e) {
      var sw = e.target.getAttribute('data-sw');
      if (sw) draft[sw] = e.target.checked;
      if (e.target.name === 'alcohol') draft.alcohol = e.target.value;
      syncFilterSheet();
    });

    // Menu : langue et thème
    $('#menu').addEventListener('click', function (e) { if (e.target.closest('[data-consent-open]')) $('#menu').close(); });
    $('#menu').addEventListener('change', function (e) {
      if (e.target.name === 'lang') {
        state.lang = e.target.value; store.set('lang', state.lang);
        applyI18n(); buildFilterSheet(); applyFilters(); renderMenu();
      } else if (e.target.name === 'theme') {
        state.theme = e.target.value; store.set('theme', state.theme); applyTheme();
      }
    });

    window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); state.installEvt = e; });
    var wasWide = window.matchMedia('(min-width: 960px)').matches;
    window.addEventListener('resize', debounce(function () {
      var wide = window.matchMedia('(min-width: 960px)').matches;
      if (wide !== wasWide) { wasWide = wide; renderList(); }
      if (wide) initMap();
      if (state.map) state.map.invalidateSize();
    }, 200));
    window.addEventListener('hashchange', openFromHash);
    // Rafraîchir « ouvert maintenant » chaque minute
    setInterval(function () { if (!document.hidden && state.items.length) { var top = $('#listPane').scrollTop; renderList(); $('#listPane').scrollTop = top; } }, 60000);
  }

  function openFromHash() {
    var m = /^#r-([nwr]\d+|[\w-]+)$/.exec(location.hash);
    if (m && state.byId.has(m[1])) openDetail(m[1]);
  }

  /* Liens venus de la page d'accueil : ?q=burger, ?ouvert=1, ?pres=1, ?vue=liste */
  function applyUrlParams() {
    var p;
    try { p = new URLSearchParams(location.search); } catch (e) { state.urlRead = true; return; }
    var q = p.get('q');
    if (q) {
      var input = $('#q');
      input.value = q;
      $('#qClear').hidden = false;
      state.filters.q = q;
    }
    state.urlRead = true;
    var f = state.filters;
    function set(param, key, allowed) {
      (p.get(param) || '').split(',').forEach(function (v) { if (v && (!allowed || allowed.indexOf(v) !== -1)) f[key].add(v); });
    }
    if (p.get('statut') === 'verifie') VERIFIED.forEach(function (l) { f.levels.add(l); }); else set('statut', 'levels', LEVELS);
    set('prix', 'prices', PRICES); set('cuisine', 'cuisines'); set('type', 'kinds', KINDS); set('famille', 'fam', FAMILY);
    if (['noconf', 'no', 'yes'].indexOf(p.get('alcool')) !== -1) f.alcohol = p.get('alcool');
    // Valeur comparée aux options, jamais insérée dans un sélecteur (une adresse piégée ne casse plus la page)
    if (p.get('tri') && Array.prototype.some.call($('#sort').options, function (o) { return o.value === p.get('tri') && !o.disabled; })) { state.sort = p.get('tri'); $('#sort').value = state.sort; }
    if (p.get('ouvert')) state.filters.openNow = true;
    if (p.get('vue') === 'liste' || q) setView('list');
    return !!p.get('pres');
  }

  /* ---------- Démarrage ---------- */
  function start() {
    applyTheme();
    applyI18n();
    var st = store.status();
    if (st.corrupted.length) storageNotice('corrupted');
    else if (st.noStore) storageNotice('nostore');
    else if (!st.available) storageNotice('memory');
    document.addEventListener('tayyib-consent', function () { renderList(); });
    store.on(function (type) { if (type === 'corrupted' || (type === 'memory' && !document.getElementById('storeNotice'))) storageNotice(type); });
    bind();
    setView(window.matchMedia('(min-width: 960px)').matches ? 'list' : state.view, true);
    // Lire tous les critères AVANT les données : un seul premier tri/rendu des résultats.
    var near = applyUrlParams();
    renderList();
    // Carte visible : lancement en parallèle des données. Vue liste mobile :
    // aucun chargement Leaflet avant le passage en carte (setView).
    initMap();
    loadData().then(function () {
      openFromHash();
      if (near) locate();
    });
    if ('serviceWorker' in navigator && !IS_NATIVE && location.protocol === 'https:') {
      navigator.serviceWorker.register(ROOT + 'sw.js').catch(function () { /* hors ligne indisponible */ });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
