/* Outils du site Tayyib : On mange quoi ?, budget, recherche par plat, comparateur, alertes,
   favoris et comparaison depuis les fiches. Tout se passe dans le navigateur, à partir de
   data/restaurants.json, data/meta.json et data/changes.json : aucune donnée personnelle
   ne quitte l'appareil (favoris et réglages d'alertes restent dans le stockage local). */
(function () {
  'use strict';
  var HAS_DOM = typeof document !== 'undefined';
  var cfgEl = HAS_DOM ? document.getElementById('tool-cfg') : null;
  var CFG = cfgEl ? JSON.parse(cfgEl.textContent) : {};
  var BASE = CFG.base || '/';
  var TOOL = CFG.tool || '';
  var H = HAS_DOM ? window.TayyibHours : null;
  /* Règles halal communes (www/halal.js) ; en test (Node), chargées directement */
  var HL = HAS_DOM ? window.TayyibHalal : require('./halal.js');
  var MAX_CMP = 4;

  /* ---------- utilitaires ---------- */
  function $(s, r) { return (r || document).querySelector(s); }
  function $all(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  /* Stockage : module commun www/storage.js (mode temporaire si l'appareil refuse, valeurs corrompues effacées) */
  var store = (HAS_DOM && window.TayyibStore) || (function () {
    var m = {};
    return { get: function (k, d) { return k in m ? m[k] : d; }, set: function (k, v) { m[k] = v; return false; }, del: function (k) { delete m[k]; },
      wipe: function () { m = {}; }, status: function () { return { persistent: false }; }, on: function () {}, setNoStore: function () {} };
  })();
  function safeUrl(u) { return typeof u === 'string' && /^https?:\/\/[^\s"'<>`]+\.[^\s"'<>`]+$/i.test(u.trim()) ? u.trim() : null; }
  /* Message exact : jamais « enregistré » si rien ne l'a été */
  function saved(ok, msg) { toast(ok ? msg : msg + ' ' + (store.why ? store.why() : 'pour cette visite seulement : ce navigateur n’enregistre rien')); }
  function norm(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
      .replace(/œ/g, 'oe').replace(/æ/g, 'ae').replace(/[^a-z0-9]+/g, ' ').trim();
  }
  function val(x) { return x && typeof x === 'object' && !Array.isArray(x) ? x.v : x; }
  function meta(x) { return x && typeof x === 'object' && !Array.isArray(x) ? x : {}; }
  function isNum(x) { return typeof x === 'number' && isFinite(x); }
  function eur(v) { return (Math.round(v * 100) / 100).toString().replace('.', ',') + ' €'; }
  var MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
  function frDate(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '');
    return m ? (+m[3]) + ' ' + MONTHS[+m[2] - 1] + ' ' + m[1] : '';
  }
  function today() {
    var p = new Intl.DateTimeFormat('fr-CA', { timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
    return p.slice(0, 10);
  }
  function km(a, b) {
    var R = 6371, toR = Math.PI / 180, dLat = (b.lat - a.lat) * toR, dLon = (b.lon - a.lon) * toR;
    var x = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a.lat * toR) * Math.cos(b.lat * toR) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
    return 2 * R * Math.asin(Math.sqrt(x));
  }
  function distTxt(d) { return d < 1 ? Math.round(d * 100) * 10 + ' m' : (Math.round(d * 10) / 10).toString().replace('.', ',') + ' km'; }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function toast(msg) {
    var el = $('#t-toast');
    if (!el) { el = document.createElement('div'); el.id = 't-toast'; el.className = 't-toast'; el.setAttribute('role', 'status'); document.body.appendChild(el); }
    el.textContent = msg; el.classList.add('on');
    clearTimeout(el._t); el._t = setTimeout(function () { el.classList.remove('on'); }, 2400);
  }

  /* ---------- statistiques d'usage (GoatCounter, si configuré : sans cookie) ---------- */
  function track(name) {
    try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: 'outil/' + name, title: name, event: true }); } catch (e) { /* facultatif */ }
  }

  /* ---------- données ---------- */
  var cache = {};
  function getJSON(path) {
    if (!cache[path]) {
      cache[path] = fetch(BASE + path, { cache: 'no-cache' }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      });
    }
    return cache[path];
  }
  function loadAll() {
    return Promise.all([getJSON('data/restaurants.json'), getJSON('data/meta.json')]).then(function (res) {
      var items = (res[0].items || []).map(prepare);
      return { items: items, meta: res[1], byId: items.reduce(function (m, it) { m[it.id] = it; return m; }, Object.create(null)) }; // sans prototype : « constructor », « toString »… ne sont pas des fiches
    });
  }
  function prepare(it) {
    if (it.oh && H) { try { it._week = H.parse(it.oh); } catch (e) { it._week = null; } }
    if (HL) it.halal = HL.current(it, today());
    it._price = priceOf(it);
    return it;
  }

  /* ---------- prix ----------
     Quatre natures, jamais confondues :
     - prix moyen vérifié (prixMoyen : par personne, avec date et source) ;
     - menu ou formule (offre datée avec un prix : un repas complet) ;
     - fourchette estimée (d'après le type d'établissement) ;
     - prix d'un plat (carte) : un plat à 8 € ne dit pas qu'un repas coûte moins de 10 €. */
  var BUCKETS = { lt15: [0, 15], '15-30': [15, 30], gt30: [30, Infinity] };
  var MEAL_OFFERS = ['menu', 'iftar', 'suhoor', 'buffet'];
  // Prix « vérifié » : daté ET sourcé (lien ou document, ou relevé par Tayyib / donné par le restaurateur).
  // Mêmes règles que price_info (build_seo.py) et check_data.py.
  var PRICE_BY = { tayyib: 1, restaurateur: 1 };
  function verifiedAvg(it) { var v = val(it.prixMoyen), m = meta(it.prixMoyen); return isNum(v) && m.date && (m.src || PRICE_BY[m.by]) ? v : null; }
  function menuOk(it) { return !!(it.menuDate && (it.menuSrc || PRICE_BY[it.menuBy])); }
  function priceOf(it) {
    // Prix moyen « vérifié » seulement s'il est daté ET sourcé (src ou by) ; sinon il est ignoré
    var pm = verifiedAvg(it);
    if (pm != null) return { kind: 'moyen', lo: pm, hi: pm, ver: true, date: meta(it.prixMoyen).date, src: meta(it.prixMoyen).src, txt: 'Environ ' + eur(pm) + ' par personne' };
    var b = BUCKETS[it.price];
    var ps = menuOk(it) ? (it.dishes || []).map(function (d) { return d.price; }).filter(isNum) : [];
    if (ps.length) {
      var lo = Math.min.apply(null, ps), hi = Math.max.apply(null, ps);
      return { kind: 'plats', lo: lo, hi: hi, ver: true, date: it.menuDate, src: it.menuSrc, est: b || null,
        txt: (lo === hi ? 'Plats à ' + eur(lo) : 'Plats de ' + eur(lo) + ' à ' + eur(hi)) + ' (prix des plats, pas d’un repas)' };
    }
    if (b) return { kind: 'estime', lo: b[0], hi: b[1], ver: false, txt: { lt15: 'Moins de 15 €', '15-30': '15 à 30 €', gt30: 'Plus de 30 €' }[it.price] + ' par personne (estimé)' };
    return null;
  }
  function mealOffers(it, lo, hi) {
    return activeOffers(it, MEAL_OFFERS).filter(function (o) { return isNum(o.price) && o.price >= lo && o.price <= hi; });
  }
  /* 'moyen' : prix moyen vérifié dans la tranche ; 'menu' : menu ou formule en cours dans la tranche ;
     'estime' : fourchette estimée qui recoupe la tranche ; 'plat' : seuls des plats sont dans la tranche ; null : rien */
  function budgetFit(it, lo, hi) {
    var pm = verifiedAvg(it);
    if (pm != null) return pm >= lo && pm <= hi ? 'moyen' : null;
    if (mealOffers(it, lo, hi).length) return 'menu';
    var b = BUCKETS[it.price];
    if (b && b[0] < hi && b[1] > lo) return 'estime';
    if (dishesIn(it, lo, hi).length) return 'plat';
    return null;
  }
  function dishesIn(it, lo, hi) {
    return menuOk(it) ? (it.dishes || []).filter(function (d) { return isNum(d.price) && d.price >= lo && d.price <= hi; }) : [];
  }
  /* Saisie d'un budget : nombres positifs, minimum ≤ maximum. Renvoie {lo, hi} ou {error} */
  function parseBudget(minTxt, maxTxt) {
    function num(t) { t = String(t == null ? '' : t).trim().replace(',', '.').replace(/\s*€$/, ''); return t === '' ? null : Number(t); }
    var a = num(minTxt), b = num(maxTxt);
    if ((a !== null && !isFinite(a)) || (b !== null && !isFinite(b))) return { error: 'Indiquez des montants en chiffres, par exemple 12 ou 12,50.' };
    if ((a !== null && a < 0) || (b !== null && b < 0)) return { error: 'Un budget ne peut pas être négatif.' };
    if (b !== null && b === 0) return { error: 'Le maximum doit être supérieur à 0 €.' };
    if (a !== null && b !== null && a > b) return { error: 'Le minimum dépasse le maximum : inversez-les.' };
    if (a === null && b === null) return { error: 'Indiquez au moins un minimum ou un maximum.' };
    return { lo: a || 0, hi: b === null ? Infinity : b };
  }
  function parseGuests(t) {
    var n = Number(String(t || '').trim());
    return Number.isInteger(n) && n >= 1 && n <= 60 ? n : null;
  }
  function activeOffers(it, types) {
    var d = today();
    return (it.offers || []).filter(function (o) {
      return (!o.from || o.from <= d) && (!o.to || o.to >= d) && (!types || types.indexOf(o.type) !== -1);
    });
  }

  /* ---------- statut halal, horaires ---------- */
  var VERIFIED = ['certification', 'fournisseurs'];
  function allHalal(it) { return HL ? HL.allHalal(it, today(), null) : null; }
  function alcoholInfo(it) { return HL ? HL.alcohol(it) : { value: null, nature: null }; }
  var NATURE = { verifie: 'vérifié', declare: 'déclaré', communautaire: 'communautaire' };
  function halalOk(it, req) {
    if (req === 'verified') return VERIFIED.indexOf(it.halal) !== -1;
    if (req === 'declared') return VERIFIED.indexOf(it.halal) !== -1 || it.halal === 'declare';
    return true;
  }
  function openState(it) {
    if (!it._week || !H) return null;
    var s = H.status(it._week, H.parisNow());
    return s ? s : null;
  }
  function openTxt(it) {
    var s = openState(it);
    if (!s) return it.oh ? 'Horaires : ' + it.oh : 'Horaires non renseignés';
    if (s.open) return 'Ouvert' + (s.until != null ? ' · ferme à ' + H.fmt(s.until) : '');
    if (s.next) return 'Fermé · ouvre ' + (s.next.inDays === 0 ? 'à ' : s.next.inDays === 1 ? 'demain à ' : 'plus tard à ') + H.fmt(s.next.min);
    return 'Fermé';
  }
  function isRestaurant(it) { return !it.kind; }

  /* ---------- favoris et comparaison (partagés avec la carte) ---------- */
  function favs() { return store.get('favs', []); }
  function isFav(id) { return favs().indexOf(id) !== -1; }
  function toggleFav(id) {
    var f = favs(), i = f.indexOf(id);
    var added = i === -1;
    if (added) f.push(id); else f.splice(i, 1);
    saved(store.set('favs', f), added ? 'Ajouté aux favoris' : 'Retiré des favoris'); syncButtons();
  }
  function cmpList() { return store.get('compare', []); }
  function toggleCmp(id) {
    var c = cmpList(), i = c.indexOf(id);
    var msg;
    if (i !== -1) { c.splice(i, 1); msg = 'Retiré du comparateur'; }
    else if (c.length >= MAX_CMP) { toast('Quatre restaurants au maximum : retirez-en un d’abord'); return; }
    else { c.push(id); msg = 'Ajouté au comparateur'; track('comparer'); }
    saved(store.set('compare', c), msg); syncButtons();
    if (TOOL === 'comparer') renderCompare();
  }
  function syncButtons() {
    $all('[data-fav]').forEach(function (b) {
      var on = isFav(b.getAttribute('data-fav'));
      b.hidden = false; b.setAttribute('aria-pressed', on);
      var sp = b.querySelector('span'); if (sp) sp.textContent = on ? 'Favori ✓' : 'Favori';
    });
    $all('[data-cmp]').forEach(function (b) {
      var on = cmpList().indexOf(b.getAttribute('data-cmp')) !== -1;
      b.hidden = false; b.setAttribute('aria-pressed', on);
      var sp = b.querySelector('span'); if (sp) sp.textContent = on ? 'Comparé ✓' : 'Comparer';
    });
    var tray = $('#cmpTray'), n = cmpList().length;
    if (TOOL === 'comparer') n = 0;
    if (!tray && n) {
      tray = document.createElement('div'); tray.id = 'cmpTray'; tray.className = 'cmp-tray';
      document.body.appendChild(tray);
    }
    if (tray) {
      tray.hidden = !n;
      tray.innerHTML = n ? '<a class="btn btn-primary" href="' + esc(BASE) + 'comparer/">Comparer (' + n + ')</a>' +
        '<button type="button" class="btn" data-cmp-clear>Vider</button>' : '';
    }
  }
  if (HAS_DOM) document.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-fav],[data-cmp],[data-cmp-clear]');
    if (!b) return;
    ev.preventDefault();
    if (b.hasAttribute('data-fav')) toggleFav(b.getAttribute('data-fav'));
    else if (b.hasAttribute('data-cmp')) toggleCmp(b.getAttribute('data-cmp'));
    else { store.set('compare', []); syncButtons(); if (TOOL === 'comparer') renderCompare(); }
  });

  /* ---------- géolocalisation ---------- */
  var here = null;
  function locate() {
    return new Promise(function (ok, ko) {
      if (here) return ok(here);
      if (!navigator.geolocation) return ko(new Error('indisponible'));
      navigator.geolocation.getCurrentPosition(function (p) {
        here = { lat: p.coords.latitude, lon: p.coords.longitude }; ok(here);
      }, ko, { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 });
    });
  }

  /* ---------- carte d'un restaurant (résultats) ---------- */
  function labels(it, M) {
    if (it.kind) return [M.kinds[it.kind] || it.kind];
    return (it.cuisines || []).filter(function (c) { return c !== 'autre'; }).map(function (c) { return M.cuisines[c] || c; });
  }
  function lvlBadge(it, M) { return '<span class="lvl lvl-' + esc(it.halal) + '">' + esc(M.levels[it.halal] || it.halal) + '</span>'; }
  function resultCard(it, M, opts) {
    opts = opts || {};
    var p = it._price, d = here ? km(here, it) : null, os = openState(it);
    var lines = [];
    lines.push('<p class="card-meta">' + esc([labels(it, M).join(', '), it.loc].filter(Boolean).join(' · ')) + '</p>');
    if (opts.extra) lines.push(opts.extra);
    lines.push('<p class="card-census">' + esc(it.recensementDate ? 'Source consultée le ' + frDate(it.recensementDate) : 'Recensement documentaire non renseigné') + '</p>');
    lines.push('<p class="card-line"><span>' + (p ? esc(p.txt) + (p.ver ? ' <em class="pv">relevé' + (p.date ? ' le ' + esc(frDate(p.date)) : '') + '</em>' : '') : 'Prix non renseigné') + '</span></p>');
    lines.push('<p class="card-line"><span class="' + (os && os.open ? 'st-open' : '') + '">' + esc(openTxt(it)) + '</span>' + (d != null ? '<span class="dist">' + distTxt(d) + '</span>' : '') + '</p>');
    var tags = [lvlBadge(it, M)];
    var ah = allHalal(it);
    if (ah === 'verifie' || ah === 'declare') tags.push('<span class="tag tag-strong">Tout halal · ' + NATURE[ah] + '</span>');
    var al = alcoholInfo(it);
    if (al.value === false && (al.nature === 'verifie' || al.nature === 'declare')) tags.push('<span class="tag">Sans alcool · ' + NATURE[al.nature] + '</span>');
    activeOffers(it).slice(0, 2).forEach(function (o) { tags.push('<span class="tag tag-offer">' + esc(M.offerTypes[o.type] || 'Offre') + '</span>'); });
    var acts = '<div class="r-acts"><a class="btn btn-primary" href="' + esc(BASE + (it.page || 'carte/#r-' + it.id)) + '">Voir la fiche</a>' +
      '<button type="button" class="btn" data-fav="' + esc(it.id) + '" aria-pressed="false"><span>Favori</span></button>' +
      (isRestaurant(it) ? '<button type="button" class="btn" data-cmp="' + esc(it.id) + '" aria-pressed="false"><span>Comparer</span></button>' : '') +
      '<a class="btn" href="https://www.google.com/maps/dir/?api=1&amp;destination=' + it.lat + ',' + it.lon + '" target="_blank" rel="noopener">Itinéraire</a>' +
      (opts.more || '') + '</div>';
    return '<li class="card rcard"><h3 class="card-name">' + esc(it.name) + '</h3>' + lines.join('') + '<div class="tags">' + tags.join('') + '</div>' + acts + '</li>';
  }
  function fillLocSelect(sel, items) {
    if (!sel || sel._filled) return;
    sel._filled = true;
    var deps = { '75': 'Paris', '92': 'Hauts-de-Seine', '93': 'Seine-Saint-Denis', '94': 'Val-de-Marne' };
    Object.keys(deps).forEach(function (dep) {
      var locs = {};
      items.forEach(function (it) { if (it.dep === dep && it.loc) locs[it.loc] = (locs[it.loc] || 0) + 1; });
      var keys = Object.keys(locs).sort(function (a, b) {
        var na = parseInt(a.replace(/\D/g, ''), 10), nb = parseInt(b.replace(/\D/g, ''), 10);
        return dep === '75' && na && nb ? na - nb : a.localeCompare(b, 'fr');
      });
      if (!keys.length) return;
      var g = document.createElement('optgroup'); g.label = deps[dep];
      keys.forEach(function (k) { var o = document.createElement('option'); o.value = 'loc:' + k; o.textContent = k + ' (' + locs[k] + ')'; g.appendChild(o); });
      sel.appendChild(g);
    });
  }
  function fail(box, msg) { box.innerHTML = '<p class="empty">' + esc(msg) + '</p>'; }
  var LOAD_ERR = 'Impossible de charger la liste des restaurants. Vérifiez votre connexion puis rechargez la page.';

  /* ================= F01 — On mange quoi ? =================
     Chaque critère saisi est une contrainte : jamais élargie sans que la personne le demande.
     « Surprends-moi » garde toutes les contraintes (lieu, budget, halal, préférences, groupe)
     et ne laisse au hasard que l'envie et l'ambiance. */
  var FAMILY_KEYS = ['chaiseHaute', 'menuEnfant', 'tableLanger', 'poussette', 'jeux', 'grandesTables', 'parking', 'calme', 'groupes', 'pmr'];
  function famInfo(it, key) {
    var f = it.family || {}, x = f[key], v = val(x);
    if (key === 'pmr' && v == null && it.wheelchair) { v = it.wheelchair === 'yes' ? true : it.wheelchair === 'no' ? false : 'partiel'; x = { by: 'osm' }; }
    if (key === 'calme') return { ok: v === 'calme', by: meta(x).by };
    return { ok: v === true, by: meta(x).by };
  }
  var BY_NATURE = { tayyib: 'vérifié', restaurateur: 'déclaré', communaute: 'communautaire', osm: 'communautaire' };
  function eatCriteria(f, mode, D) {
    var M = D.meta, out = [];
    var where = f.where.value;
    if (where === 'near' && here) {
      var r = parseFloat(f.radius.value) || 2;
      out.push({ key: 'where', relax: 'Élargir à 5 km', test: function (it) { return km(here, it) <= r; },
        why: function (it) { return 'À ' + distTxt(km(here, it)) + ' de vous'; } });
    } else if (where.indexOf('loc:') === 0) {
      var loc = where.slice(4);
      out.push({ key: 'where', relax: 'Toute la zone', test: function (it) { return it.loc === loc; }, why: function () { return 'À ' + loc; } });
    }
    if (f.budget.value) {
      var lim = f.budget.value.split('-').map(Number), lo = lim[0], hi = lim[1] || Infinity;
      out.push({ key: 'budget', relax: 'Ignorer le budget', test: function (it) { var b = budgetFit(it, lo, hi); return b === 'moyen' || b === 'menu' || b === 'estime'; },
        why: function (it) {
          var b = budgetFit(it, lo, hi);
          if (b === 'moyen') return 'Prix moyen vérifié : ' + eur(val(it.prixMoyen)) + ' par personne';
          if (b === 'menu') { var o = mealOffers(it, lo, hi)[0]; return (M.offerTypes[o.type] || 'Menu') + ' à ' + eur(o.price) + ' en ce moment'; }
          return 'Budget estimé : ' + it._price.txt.replace(' (estimé)', '') + ' (fourchette estimée, à confirmer)';
        } });
    }
    if (mode !== 'surprise' && f.envie.value) {
      var c = f.envie.value;
      out.push({ key: 'envie', relax: 'Toutes les cuisines', test: function (it) { return (it.cuisines || []).indexOf(c) !== -1; },
        why: function () { return 'Cuisine : ' + (M.cuisines[c] || c); } });
    }
    var n = parseGuests(f.people.value) || 1;
    if (n >= 8) {
      out.push({ key: 'people', relax: 'Ignorer la taille du groupe', test: function (it) { return it.reservation === true || famInfo(it, 'groupes').ok || famInfo(it, 'grandesTables').ok; },
        why: function (it) { return it.reservation === true ? 'Prend les réservations (groupe de ' + n + ')' : 'Accueille les groupes'; } });
    }
    var req = f.halal.value;
    if (req !== 'all') {
      out.push({ key: 'halal', relax: 'Tous les statuts halal', test: function (it) { return halalOk(it, req); },
        why: function (it) { return 'Statut halal : ' + (M.levels[it.halal] || it.halal); } });
    }
    if (mode !== 'surprise' && f.ambiance.value) {
      var amb = f.ambiance.value, AMB = { table: 'Restaurant à table', rapide: 'Sur le pouce', terrasse: 'Terrasse', gastro: 'Table gastronomique' };
      out.push({ key: 'ambiance', relax: 'Toutes les ambiances', why: function () { return AMB[amb]; }, test: function (it) {
        if (amb === 'table') return it.type === 'restaurant';
        if (amb === 'rapide') return it.type === 'fast_food' || it.takeaway === true;
        if (amb === 'terrasse') return it.terrace === true;
        if (amb === 'gastro') return it.gastro === true;
        return true;
      } });
    }
    if (f.noalc.checked) out.push({ key: 'noalc', relax: 'Retirer « sans alcool »', test: function (it) { var a = alcoholInfo(it); return a.value === false && (a.nature === 'verifie' || a.nature === 'declare'); },
      why: function (it) { return 'Sans alcool (' + NATURE[alcoholInfo(it).nature] + ')'; } });
    if (f.full.checked) out.push({ key: 'full', relax: 'Retirer « tout halal »', test: function (it) { var a = allHalal(it); return a === 'verifie' || a === 'declare'; },
      why: function (it) { return 'Tout halal (' + NATURE[allHalal(it)] + ')'; } });
    if (f.veg.checked) out.push({ key: 'veg', relax: 'Retirer « végétarien »', test: function (it) { return !!it.veg; }, why: function () { return 'Options végétariennes (OpenStreetMap)'; } });
    if (f.open.checked) out.push({ key: 'open', relax: 'Retirer « ouvert maintenant »', test: function (it) { var s = openState(it); return !!(s && s.open); }, why: function (it) { return openTxt(it); } });
    $all('[name=fam]:checked', f).forEach(function (cb) {
      var k = cb.value, label = cb.parentNode.textContent.trim();
      out.push({ key: 'fam:' + k, relax: 'Retirer « ' + label.toLowerCase() + ' »', test: function (it) { return famInfo(it, k).ok; },
        why: function (it) { var b = famInfo(it, k).by; return label + (BY_NATURE[b] ? ' (' + BY_NATURE[b] + ')' : ''); } });
    });
    return out;
  }
  /* État d'un formulaire dans l'adresse (partage, retour arrière, actualisation). Jamais de coordonnées :
     « autour de moi » s'écrit where=near, la position est redemandée à l'ouverture. */
  function formToUrl(form, skip) {
    var p = new URLSearchParams(), multi = {};
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el.name || (skip || []).indexOf(el.name) !== -1 || el.type === 'submit' || el.type === 'button') return;
      if (el.type === 'checkbox') { if (el.checked !== el.defaultChecked || el.checked) { multi[el.name] = multi[el.name] || []; if (el.checked) multi[el.name].push(el.value); } return; }
      if (el.type === 'radio') { if (el.checked && !el.defaultChecked) p.set(el.name, el.value); return; }
      var def = el.tagName === 'SELECT' ? (Array.prototype.filter.call(el.options, function (o) { return o.defaultSelected; })[0] || el.options[0] || {}).value : el.defaultValue;
      if (String(el.value) !== String(def || '') && String(el.value).trim() !== '') p.set(el.name, String(el.value).trim().slice(0, 80));
    });
    Object.keys(multi).forEach(function (k) { if (multi[k].length) p.set(k, multi[k].join(',')); });
    var qs = p.toString();
    history.replaceState(history.state, '', qs ? '?' + qs : location.pathname);
  }
  function urlToForm(form, skip) {
    var p = new URLSearchParams(location.search), any = false;
    p.forEach(function (v, k) {
      if ((skip || []).indexOf(k) !== -1) return;
      var els = form.querySelectorAll('[name="' + k.replace(/[^\w-]/g, '') + '"]');
      if (!els.length) return;
      var vals = v.split(',');
      Array.prototype.forEach.call(els, function (el) {
        if (el.type === 'checkbox') el.checked = vals.indexOf(el.value) !== -1;
        else if (el.type === 'radio') el.checked = el.value === v;
        else if (el.tagName === 'SELECT') { if (Array.prototype.some.call(el.options, function (o) { return o.value === v; })) el.value = v; }
        else el.value = v.slice(0, 80);
      });
      any = true;
    });
    return any;
  }
  function initEat() {
    var form = $('#eat'), box = $('#eatResult'), radiusRow = $('#eatRadius');
    var D, pool = [], seen = [], crit = [], lastMode = 'criteria', shown = 0;
    loadAll().then(function (d) {
      D = d; fillLocSelect(form.where, d.items); form.classList.remove('loading');
      // Adresse partagée ou retour arrière : l'adresse prime sur les préférences
      if (urlToForm(form)) { syncRadius(); run('criteria'); } else prefill();
    }).catch(function () { fail(box, LOAD_ERR); });
    function prefill() {
      var p = store.get('prefs', null);
      if (!p) return;
      if (p.budget) form.budget.value = p.budget;
      if (p.halal) form.halal.value = p.halal;
      if (p.radius) form.radius.value = String(p.radius);
      if (p.noalc) form.noalc.checked = true;
      (Array.isArray(p.fam) ? p.fam : []).forEach(function (k) { var c = form.querySelector('[name=fam][value="' + String(k).replace(/[^\w-]/g, '') + '"]'); if (c) c.checked = true; });
      $('#eatPrefsNote').hidden = false;
    }
    function syncRadius() { radiusRow.hidden = form.where.value !== 'near'; }
    form.where.addEventListener('change', syncRadius); syncRadius();
    form.addEventListener('submit', function (ev) { ev.preventDefault(); run('criteria'); });
    $('#eatSurprise').addEventListener('click', function () { run('surprise'); });
    box.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-again],[data-relax],[data-all],[data-more]');
      if (!b) return;
      if (b.hasAttribute('data-again')) show();
      else if (b.hasAttribute('data-all')) { shown = 0; listAll(); }
      else if (b.hasAttribute('data-more')) listAll();
      else { relax(b.getAttribute('data-relax')); run(lastMode); }
    });
    function relax(key) {
      if (key === 'where') { form.where.value = form.where.value === 'near' && form.radius.value !== '5' ? 'near' : ''; form.radius.value = '5'; }
      if (key === 'budget') form.budget.value = '';
      if (key === 'envie') form.envie.value = '';
      if (key === 'ambiance') form.ambiance.value = '';
      if (key === 'halal') form.halal.value = 'all';
      if (key === 'people') form.people.value = '2';
      if (['noalc', 'full', 'veg', 'open'].indexOf(key) !== -1) form[key].checked = false;
      if (key.indexOf('fam:') === 0) { var c = form.querySelector('[name=fam][value="' + key.slice(4) + '"]'); if (c) c.checked = false; }
      syncRadius();
    }
    function run(mode) {
      if (!D) return;
      track(mode === 'surprise' ? 'surprends-moi' : 'on-mange-quoi');
      lastMode = mode; seen = [];
      formToUrl(form, mode === 'surprise' ? ['envie', 'ambiance'] : null);
      if (!parseGuests(form.people.value)) { box.innerHTML = '<p class="empty" role="alert">Nombre de personnes : indiquez un nombre entier entre 1 et 60.</p>'; form.people.focus(); return; }
      var needGeo = form.where.value === 'near';
      (needGeo ? locate() : Promise.resolve(null)).then(go, function () {
        box.innerHTML = '<div class="empty" role="alert"><p><strong>Position indisponible.</strong> Autorisez la localisation dans votre navigateur, ou choisissez un quartier ou une ville dans « Où ? ».</p></div>';
      });
      function go() {
        crit = eatCriteria(form, mode, D);
        pool = D.items.filter(isRestaurant).filter(function (it) {
          return (form.halal.value !== 'all' || it.halal !== 'contradictoire') && crit.every(function (c) { return c.test(it); });
        });
        if (!pool.length) {
          box.innerHTML = '<div class="empty" role="status"><p><strong>Aucune adresse ne respecte tous vos critères.</strong> Tayyib n’élargit pas la recherche sans vous : choisissez le critère à assouplir.</p><p class="chips">' +
            crit.map(function (c) { return '<button type="button" class="chip" data-relax="' + esc(c.key) + '">' + esc(c.relax) + '</button>'; }).join('') + '</p></div>';
          return;
        }
        show();
      }
    }
    function show() {
      var rest = pool.filter(function (it) { return seen.indexOf(it.id) === -1; }), loop = false;
      if (!rest.length) { loop = true; seen = seen.slice(-1); rest = pool.filter(function (it) { return seen.indexOf(it.id) === -1; }); if (!rest.length) rest = pool.slice(); }
      var pick = shuffle(rest.slice())[0];
      seen.push(pick.id);
      var n = parseGuests(form.people.value) || 1, p = pick._price, total = '';
      if (n > 1 && p && (p.kind === 'moyen' || p.kind === 'estime') && isFinite(p.hi)) {
        total = '<p class="card-kicker">Pour ' + n + ' personnes : ' + (p.kind === 'moyen' ? 'environ ' + eur(p.lo * n) : 'entre ' + eur(p.lo * n) + ' et ' + eur(p.hi * n) + ' (estimé)') + '</p>';
      }
      var why = crit.map(function (c) { return c.why(pick); }).filter(Boolean);
      var whyHtml = '<div class="why"><p class="why-t">Pourquoi cette adresse ?</p><ul>' +
        (why.length ? why.map(function (w) { return '<li>' + esc(w) + '</li>'; }).join('') : '<li>Vous n’avez fixé aucun critère : choisie au hasard parmi toutes les adresses.</li>') +
        '<li>Tirée au hasard parmi ' + pool.length + (pool.length > 1 ? ' adresses qui correspondent' : ' adresse qui correspond') + '. Aucun restaurant ne paie pour être proposé.</li></ul></div>';
      box.innerHTML = '<h2 class="h-sub">' + (lastMode === 'surprise' ? 'Surprise : vos contraintes sont gardées, seule l’envie est laissée au hasard' : 'Notre proposition') + '</h2>' +
        (loop ? '<p class="hint">Vous avez vu toutes les adresses qui correspondent : on recommence.</p>' : '') +
        '<ul class="cards one">' + resultCard(pick, D.meta, { extra: total + whyHtml, more: pool.length > 1 ? '<button type="button" class="btn" data-again>Autre idée</button>' : '' }) + '</ul>' +
        (pool.length > 1 ? '<p><button type="button" class="btn" data-all>Voir les ' + pool.length + ' adresses correspondantes</button></p>' : '') + '<div id="eatAll"></div>';
      syncButtons();
      box.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'nearest' });
      var h = box.querySelector('.card-name'); if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); }
    }
    function listAll() {
      var el = $('#eatAll'), list = pool.slice().sort(function (a, b) {
        return here ? km(here, a) - km(here, b) : a.name.localeCompare(b.name, 'fr');
      });
      shown = Math.min(list.length, shown + 20);
      el.innerHTML = '<h2 class="h-sub">' + list.length + ' adresses, ' + (here ? 'de la plus proche à la plus éloignée' : 'par ordre alphabétique') + '</h2><ul class="cards">' +
        list.slice(0, shown).map(function (it) { return resultCard(it, D.meta); }).join('') + '</ul>' +
        (shown < list.length ? '<p><button type="button" class="btn" data-more>Afficher 20 de plus</button></p>' : '');
      syncButtons();
    }
  }

  /* ================= F02 — Manger selon son budget =================
     Quatre listes distinctes : prix moyen vérifié, menus et formules, fourchette estimée,
     et « seulement des plats dans cette tranche » (un plat ne fait pas un repas). */
  function initBudget() {
    var form = $('#budget'), box = $('#budgetResult'), err = $('#budgetErr'), D;
    var SHOW = 24;
    loadAll().then(function (d) {
      D = d; fillLocSelect(form.where, d.items); fillCuisines(form.cuisine, d);
      var p = store.get('prefs', null), t = new URLSearchParams(location.search).get('t');
      var want = t || (p && p.budget);
      if (urlToForm(form, ['t', 'total', 'guests'])) want = t;
      if (want) {
        var r = form.querySelector('[name=tranche][value="' + want.replace(/[^\d-]/g, '') + '"]');
        if (r) r.checked = true;
        else if (/^\d+-\d*$/.test(want)) { var x = want.split('-'); form.querySelector('[name=tranche][value=perso]').checked = true; form.min.value = x[0]; form.max.value = x[1]; }
      }
      run();
    }).catch(function () { fail(box, LOAD_ERR); });
    form.addEventListener('change', function (ev) {
      if (ev.target.name === 'tranche' && ev.target.value !== 'perso') { form.min.value = ''; form.max.value = ''; }
      if (ev.target.name === 'total' || ev.target.name === 'guests') return;
      run();
    });
    form.addEventListener('input', function (ev) {
      if (ev.target.name === 'min' || ev.target.name === 'max') { var r = form.querySelector('[name=tranche][value=perso]'); if (r) r.checked = true; }
    });
    form.addEventListener('submit', function (ev) { ev.preventDefault(); run(); });
    $('#budgetGlobal').addEventListener('click', function () {
      track('budget-global');
      var msg = $('#globalMsg');
      var tot = parseBudget('', form.total.value), n = parseGuests(form.guests.value);
      if (tot.error) { msg.textContent = 'Budget total : ' + tot.error.charAt(0).toLowerCase() + tot.error.slice(1); return; }
      if (!n) { msg.textContent = 'Convives : indiquez un nombre entier entre 1 et 60.'; return; }
      var per = Math.floor(tot.hi / n * 100) / 100;
      form.min.value = ''; form.max.value = String(per).replace('.', ',');
      form.querySelector('[name=tranche][value=perso]').checked = true;
      msg.textContent = eur(tot.hi) + ' pour ' + n + ' : ' + eur(per) + ' par personne au maximum.';
      run();
    });
    box.addEventListener('click', function (ev) { if (ev.target.closest('[data-more]')) { SHOW += 24; run(); } });
    function range() {
      var t = (form.querySelector('[name=tranche]:checked') || {}).value || '';
      if (t === 'perso') return parseBudget(form.min.value, form.max.value);
      if (!t) return { error: 'Choisissez une tranche de budget.' };
      var p = t.split('-').map(Number);
      return { lo: p[0], hi: p[1] || Infinity };
    }
    function group(title, n, hint, html) {
      return '<section class="p-sec"><h2>' + esc(title) + ' <small>' + n + '</small></h2>' + (hint ? '<p class="hint">' + hint + '</p>' : '') + html + '</section>';
    }
    function run() {
      if (!D) return;
      var r = range();
      err.textContent = r.error || '';
      form.min.setAttribute('aria-invalid', r.error && form.querySelector('[value=perso]').checked ? 'true' : 'false');
      if (r.error) { box.innerHTML = ''; return; }
      formToUrl(form, ['total', 'guests']);
      var items = D.items.filter(isRestaurant).filter(function (it) { return it.halal !== 'contradictoire'; });
      var w = form.where.value;
      if (w.indexOf('loc:') === 0) items = items.filter(function (it) { return it.loc === w.slice(4); });
      if (form.cuisine.value) items = items.filter(function (it) { return (it.cuisines || []).indexOf(form.cuisine.value) !== -1; });
      if (form.promo.checked) items = items.filter(function (it) { return activeOffers(it).length; });
      var g = { moyen: [], menu: [], estime: [], plat: [] };
      items.forEach(function (it) { var f = budgetFit(it, r.lo, r.hi); if (f) g[f].push(it); });
      g.moyen.sort(function (a, b) { return val(a.prixMoyen) - val(b.prixMoyen); });
      var byName = function (a, b) { return a.name.localeCompare(b.name, 'fr'); };
      g.menu.sort(byName); g.plat.sort(byName);
      g.estime.sort(function (a, b) { var oa = openState(a), ob = openState(b); return (ob && ob.open ? 1 : 0) - (oa && oa.open ? 1 : 0) || byName(a, b); });
      var lbl = isFinite(r.hi) ? (r.lo ? 'entre ' + eur(r.lo) + ' et ' + eur(r.hi) : 'jusqu’à ' + eur(r.hi)) : 'à partir de ' + eur(r.lo);
      var M = D.meta, html = '<p class="h-sub">Budget ' + esc(lbl) + ' par personne.</p>';
      function src(it, p) { return p && safeUrl(p.src) ? ' · <a href="' + esc(p.src) + '" target="_blank" rel="noopener nofollow">source</a>' : ''; }
      html += group('Prix moyen vérifié', g.moyen.length, 'Prix moyen par personne relevé par Tayyib ou transmis par le restaurateur, avec sa date.',
        g.moyen.length ? '<ul class="cards">' + g.moyen.map(function (it) {
          var pm = meta(it.prixMoyen);
          return resultCard(it, M, { extra: '<p class="card-kicker">Prix moyen : ' + esc(eur(val(it.prixMoyen))) + (pm.date ? ', relevé le ' + esc(frDate(pm.date)) : '') + src(it, it._price) + '</p>' });
        }).join('') + '</ul>' : '<p class="empty">Aucun prix moyen vérifié dans cette tranche pour l’instant. <a href="' + esc(BASE) + 'proposer/?type=menu">Restaurateur : envoyez votre carte</a></p>');
      html += group('Menus et formules en cours', g.menu.length, 'Offres datées publiées par les restaurateurs ; elles disparaissent à leur date de fin.',
        g.menu.length ? '<ul class="cards">' + g.menu.map(function (it) {
          return resultCard(it, M, { extra: mealOffers(it, r.lo, r.hi).map(function (o) {
            return '<p class="card-kicker">' + esc((M.offerTypes[o.type] || 'Menu') + ' : ' + o.title + ' — ' + eur(o.price) + (o.to ? ' (jusqu’au ' + frDate(o.to) + ')' : '')) + '</p>';
          }).join('') });
        }).join('') + '</ul>' : '<p class="empty">Aucun menu en cours dans cette tranche.</p>');
      html += group('Fourchette estimée, à confirmer', g.estime.length, 'Estimée d’après le type d’établissement (un fast-food : moins de 15 €). Elle peut être fausse : vérifiez sur place.',
        g.estime.length ? '<ul class="cards">' + g.estime.slice(0, SHOW).map(function (it) { return resultCard(it, M); }).join('') + '</ul>' +
          (g.estime.length > SHOW ? '<p><button type="button" class="btn" data-more>Afficher plus</button></p>' : '') : '<p class="empty">Aucune adresse estimée dans cette tranche.</p>');
      if (g.plat.length) {
        html += group('Des plats à ce prix, sans garantie pour le repas', g.plat.length, 'Ces adresses ont des plats dans votre tranche, mais leur prix moyen n’est pas connu : un repas complet peut coûter plus.',
          '<ul class="cards">' + g.plat.map(function (it) {
            var ds = dishesIn(it, r.lo, r.hi).slice(0, 4);
            return resultCard(it, M, { extra: '<p class="card-kicker">' + esc(ds.map(function (d) { return d.name + ' (' + eur(d.price) + ')'; }).join(', ')) + (it.menuDate ? ' — carte du ' + esc(frDate(it.menuDate)) : '') + '</p>' });
          }).join('') + '</ul>');
      }
      box.innerHTML = html;
      syncButtons();
    }
  }
  function fillCuisines(sel, D) {
    if (!sel || sel._filled) return;
    sel._filled = true;
    var count = {};
    D.items.forEach(function (it) { (it.cuisines || []).forEach(function (c) { count[c] = (count[c] || 0) + 1; }); });
    [['monde', 'Cuisines du monde'], ['classique', 'Les classiques']].forEach(function (fam) {
      var g = document.createElement('optgroup'); g.label = fam[1];
      Object.keys(D.meta.cuisineFamily).filter(function (c) { return D.meta.cuisineFamily[c] === fam[0] && count[c]; })
        .sort(function (a, b) { return D.meta.cuisines[a].localeCompare(D.meta.cuisines[b], 'fr'); })
        .forEach(function (c) { var o = document.createElement('option'); o.value = c; o.textContent = D.meta.cuisines[c] + ' (' + count[c] + ')'; g.appendChild(o); });
      sel.appendChild(g);
    });
  }

  /* ================= F06 — Recherche par plat ================= */
  function lev(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    var prev = [], cur, i, j;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    var prev2 = null;
    for (i = 1; i <= a.length; i++) {
      cur = [i]; var best = i;
      for (j = 1; j <= b.length; j++) {
        var c = a[i - 1] === b[j - 1] ? 0 : 1;
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + c);
        if (prev2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) cur[j] = Math.min(cur[j], prev2[j - 2] + 1);
        if (cur[j] < best) best = cur[j];
      }
      if (best > max) return max + 1;
      prev2 = prev; prev = cur;
    }
    return prev[b.length];
  }
  function tol(s) { return s.length >= 9 ? 2 : s.length >= 4 ? 1 : 0; }
  /* Renvoie [{key, score}] : expression complète d'abord, puis mots isolés avec tolérance aux fautes */
  function findDishes(q, M) {
    var stop = {}; (M.stop || []).forEach(function (w) { stop[norm(w)] = 1; });
    var words = norm(q).split(' ').filter(function (w) { return w && !stop[w]; });
    var text = words.join(' ');
    if (!text) return [];
    var out = {};
    Object.keys(M.plats).forEach(function (k) {
      var d = M.plats[k], forms = dishForms(d);
      forms.forEach(function (f) {
        var s = null;
        if (f === text) s = 0;
        else if ((' ' + text + ' ').indexOf(' ' + f + ' ') !== -1) s = 1;
        else if (f.indexOf(' ') === -1) {
          words.forEach(function (w) {
            var t = tol(f), dd = t ? lev(w, f, t) : (w === f ? 0 : 9);
            if (dd <= t) s = Math.min(s == null ? 9 : s, 2 + dd);
            else if (w.length >= 4 && f.length > w.length && f.indexOf(w) === 0) s = Math.min(s == null ? 9 : s, 4);
          });
        } else if (lev(text, f, tol(f)) <= tol(f)) s = 2;
        if (s != null && (out[k] == null || s < out[k])) out[k] = s;
      });
    });
    return Object.keys(out).map(function (k) { return { key: k, score: out[k] }; }).sort(function (a, b) { return a.score - b.score; });
  }
  /* Formes qui comptent comme le plat : nom, vrais synonymes, déclinaisons. Les plats « proches » n'en font pas partie. */
  function dishForms(d) { return [d.label].concat(d.syn || [], d.variants || []).map(norm); }
  function dishMatches(it, key, M) {
    var d = M.plats[key], forms = dishForms(d), res = [];
    function hit(name) { var n = norm(name); return forms.some(function (f) { return (' ' + n + ' ').indexOf(' ' + f + ' ') !== -1; }); }
    (it.dishes || []).forEach(function (x) { if (hit(x.name)) res.push({ src: 'carte', name: x.name, price: menuOk(it) ? x.price : null }); });
    (it.plats || []).forEach(function (p) { if (hit(p)) res.push({ src: 'specialite', name: p }); });
    var raw = String(it.cuisineRaw || '').toLowerCase().split(/[;,]\s*/);
    (d.osm || []).forEach(function (o) { if (raw.indexOf(o) !== -1) res.push({ src: 'osm', name: 'cuisine=' + o }); });
    return res;
  }
  function freeTextMatches(it, text) {
    var res = [], words = text.split(' ').filter(function (w) { return w.length >= 3; });
    if (!words.length) return res;
    (it.dishes || []).concat((it.plats || []).map(function (p) { return { name: p, _spec: true }; })).forEach(function (x) {
      var n = norm(x.name).split(' ');
      var ok = words.every(function (w) { return n.some(function (t) { return t === w || (t.length >= 4 && lev(w, t, tol(t)) <= tol(t)); }); });
      if (ok) res.push({ src: x._spec ? 'specialite' : 'carte', name: x.name, price: !x._spec && menuOk(it) ? x.price : null });
    });
    return res;
  }
  function initPlats() {
    var form = $('#plat'), box = $('#platResult'), D;
    var q0 = new URLSearchParams(location.search).get('q') || '';
    form.q.value = q0;
    loadAll().then(function (d) { D = d; if (q0) run(); }).catch(function () { fail(box, LOAD_ERR); });
    form.addEventListener('submit', function (ev) { ev.preventDefault(); run(); });
    $all('[data-dish]').forEach(function (b) { b.addEventListener('click', function () { form.q.value = b.getAttribute('data-dish'); run(); }); });
    function run() {
      if (!D) return;
      var q = form.q.value.trim();
      history.replaceState(null, '', q ? '?q=' + encodeURIComponent(q) : location.pathname);
      if (!q) { box.innerHTML = ''; return; }
      track('plat');
      var found = findDishes(q, D.meta), M = D.meta;
      var keys = found.length ? found.filter(function (f) { return f.score === found[0].score; }).map(function (f) { return f.key; }) : [];
      var rows = [], text = norm(q);
      D.items.forEach(function (it) {
        var m = [];
        keys.forEach(function (k) { m = m.concat(dishMatches(it, k, M)); });
        if (!keys.length) m = freeTextMatches(it, text);
        if (m.length) rows.push({ it: it, m: m, rank: m.some(function (x) { return x.src === 'carte'; }) ? 0 : m.some(function (x) { return x.src === 'specialite'; }) ? 1 : 2 });
      });
      rows.sort(function (a, b) { return a.rank - b.rank || a.it.name.localeCompare(b.it.name, 'fr'); });
      var title = keys.length ? keys.map(function (k) { return M.plats[k].label; }).join(' ou ') : '« ' + q + ' »';
      var note = keys.length && found[0].score >= 2 && norm(M.plats[keys[0]].label) !== text ? '<p class="hint">Résultats pour <strong>' + esc(title) + '</strong> (recherche corrigée).</p>' : '';
      if (!rows.length) {
        box.innerHTML = note + '<div class="empty"><p><strong>Aucune adresse de Tayyib n’indique encore ' + esc(title) + '.</strong></p>' +
          '<p>Tayyib n’affiche un plat que s’il figure sur la carte d’un restaurant, dans ses spécialités citées par une source, ou dans OpenStreetMap. Nous ne devinons pas ce qu’un restaurant sert d’après son type de cuisine.</p>' +
          '<p><a class="lnk" href="' + esc(BASE) + 'proposer/?type=menu">Vous connaissez un restaurant halal qui en sert ? Signalez-le</a></p></div>' + extras;
        return;
      }
      var SRC = { carte: 'sur la carte', specialite: 'spécialité citée', osm: 'étiquette OpenStreetMap' };
      var extras = '';
      if (keys.length) {
        var sim = [], cus = [];
        keys.forEach(function (k) {
          (M.plats[k].similar || []).forEach(function (x) { if (M.plats[x] && sim.indexOf(x) === -1 && keys.indexOf(x) === -1) sim.push(x); });
          (M.plats[k].cuisines || []).forEach(function (c) { if (M.cuisinePages[c] && cus.indexOf(c) === -1) cus.push(c); });
        });
        if (cus.length) extras += '<section class="p-sec"><h2>Cuisines où ce plat est courant</h2><p class="hint">Plat non confirmé pour chaque restaurant : ces pages listent des restaurants de la cuisine, pas des restaurants qui servent ce plat.</p><p class="chips">' +
          cus.map(function (c) { return '<a class="chip" href="' + esc(BASE + 'halal/' + c + '/') + '">' + esc(M.cuisinePages[c]) + '</a>'; }).join('') + '</p></section>';
        if (sim.length) extras += '<section class="p-sec"><h2>Plats proches</h2><p class="hint">Des plats différents, que l’on confond parfois avec celui-ci.</p><p class="chips">' +
          sim.map(function (x) { return '<a class="chip" href="?q=' + encodeURIComponent(M.plats[x].label) + '">' + esc(M.plats[x].label) + '</a>'; }).join('') + '</p></section>';
      }
      box.innerHTML = note + '<p class="h-sub">' + rows.length + (rows.length > 1 ? ' adresses' : ' adresse') + ' pour ' + esc(title) + '.</p><ul class="cards">' +
        rows.slice(0, 60).map(function (r) {
          var it = r.it, extra = '<ul class="dish-hits">' + r.m.slice(0, 4).map(function (x) {
            return '<li><strong>' + esc(x.name) + '</strong>' + (isNum(x.price) ? ' · ' + eur(x.price) : '') + ' <small>' + esc(SRC[x.src]) +
              (x.src === 'carte' && it.menuDate ? ', carte du ' + esc(frDate(it.menuDate)) : '') + (x.src === 'specialite' && it.srcName ? ' par ' + esc(it.srcName) : '') + '</small></li>';
          }).join('') + '</ul>';
          return resultCard(it, M, { extra: extra });
        }).join('') + '</ul>' + extras;
      syncButtons();
    }
  }

  /* ================= F08 — Comparateur =================
     Compare des données normalisées (valeurs), jamais du HTML ; aucune note inventée.
     Lien partagé : comparer/?ids=a,b,c (affiché sans toucher à la comparaison enregistrée). */
  var CD = null, CMP_SHARED = null;
  function initCompare() {
    var box = $('#cmpResult');
    var p = new URLSearchParams(location.search).get('ids');
    if (p) CMP_SHARED = p.split(',').filter(function (x) { return /^[\w-]{1,40}$/.test(x); }).slice(0, MAX_CMP);
    loadAll().then(function (d) {
      CD = d;
      $('#cmpNames').innerHTML = d.items.filter(isRestaurant).map(function (it) { return '<option value="' + esc(it.name + ' — ' + (it.loc || '')) + '">'; }).join('');
      fillFavSelect();
      renderCompare();
    }).catch(function () { fail(box, LOAD_ERR); });
    $('#cmpAdd').addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (!CD) return;
      var v = this.q.value.trim(), it = CD.items.filter(function (x) { return isRestaurant(x) && (x.name + ' — ' + (x.loc || '')) === v; })[0];
      if (!it) { var n = norm(v); it = CD.items.filter(function (x) { return isRestaurant(x) && norm(x.name) === n; })[0]; }
      if (!it) { toast('Restaurant introuvable : choisissez-le dans la liste'); return; }
      CMP_SHARED = null;
      if (cmpList().indexOf(it.id) === -1) toggleCmp(it.id);
      this.q.value = '';
    });
    $('#cmpFavAdd').addEventListener('click', function () {
      var id = $('#cmpFav').value; if (!id) return;
      CMP_SHARED = null;
      if (cmpList().indexOf(id) === -1) toggleCmp(id);
      fillFavSelect();
    });
    $('#cmpGeo').addEventListener('click', function () { locate().then(renderCompare, function () { toast('Position indisponible'); }); });
    $('#cmpDiff').addEventListener('change', renderCompare);
    $('#cmpEmpty').addEventListener('change', renderCompare);
    $('#cmpShare').addEventListener('click', function () {
      var ids = CMP_SHARED || cmpList();
      if (!ids.length) { toast('Ajoutez d’abord des restaurants'); return; }
      share(location.origin + location.pathname + '?ids=' + ids.join(','), 'Comparaison Tayyib');
    });
  }
  function fillFavSelect() {
    var sel = $('#cmpFav'); if (!sel || !CD) return;
    var f = favs().filter(function (id) { return CD.byId[id] && isRestaurant(CD.byId[id]) && cmpList().indexOf(id) === -1; });
    sel.innerHTML = '<option value="">' + (f.length ? 'Choisir dans mes favoris…' : 'Aucun favori à ajouter') + '</option>' +
      f.map(function (id) { return '<option value="' + esc(id) + '">' + esc(CD.byId[id].name) + '</option>'; }).join('');
    sel.disabled = !f.length; $('#cmpFavAdd').disabled = !f.length;
  }
  /* Une ligne = { label, get(it) → { v: valeur comparable (null si inconnue), t: texte } } */
  function compareRows(M) {
    function yn(v) { return v === true || v === 'yes' ? 'Oui' : v === false || v === 'no' ? 'Non' : v === 'limited' || v === 'partiel' ? 'Partiel' : null; }
    return [
      ['Prix', function (it) { var p = it._price; return p ? { v: p.kind + ':' + p.lo + '-' + p.hi, t: p.txt + (p.ver && p.date ? ' (relevé le ' + frDate(p.date) + ')' : '') } : null; }],
      ['Distance', function (it) { return here ? { v: Math.round(km(here, it) * 10) / 10, t: distTxt(km(here, it)) } : null; }],
      ['Cuisine', function (it) { var l = labels(it, M).join(', '); return l ? { v: l, t: l } : null; }],
      ['Statut halal', function (it) { return { v: it.halal, t: M.levelsLong[it.halal] || M.levels[it.halal], badge: true }; }],
      ['Tout halal', function (it) { var a = allHalal(it); return a ? { v: a, t: a === 'communautaire' ? 'Selon OpenStreetMap (non vérifié)' : 'Oui (' + NATURE[a] + ')' } : null; }],
      ['Alcool servi', function (it) { var a = alcoholInfo(it); return a.value == null ? null : { v: a.value + ':' + a.nature, t: yn(a.value) + ' (' + NATURE[a.nature] + ')' }; }],
      ['Horaires', function (it) { return it._week ? { v: openTxt(it), t: openTxt(it) } : null; }],
      ['Offres en cours', function (it) { var o = activeOffers(it); return o.length ? { v: o.map(function (x) { return x.title; }).join('|'), t: o.map(function (x) { return x.title + (isNum(x.price) ? ' (' + eur(x.price) + ')' : ''); }).join(', ') } : null; }],
      ['Services', function (it) { var x = []; if (it.takeaway) x.push('À emporter'); if (it.delivery) x.push('Livraison'); if (it.terrace) x.push('Terrasse'); return x.length ? { v: x.join(','), t: x.join(', ') } : null; }],
      ['Réservation', function (it) { var r = yn(it.reservation); return r ? { v: r, t: r } : null; }],
      ['Équipements familles', function (it) { var x = FAMILY_KEYS.filter(function (k) { return famInfo(it, k).ok; }).map(function (k) { return API.FAMILY_LABEL[k].toLowerCase(); }); return x.length ? { v: x.join(','), t: x.join(', ') } : null; }],
      ['Accessibilité', function (it) { var w = yn(it.wheelchair); return w ? { v: w, t: 'Fauteuil roulant : ' + w } : null; }]
    ];
  }
  function renderCompare() {
    var box = $('#cmpResult');
    if (!CD || !box) return;
    var M = CD.meta, shared = !!CMP_SHARED;
    var ids = (CMP_SHARED || cmpList()).filter(function (id) { return CD.byId[id]; }), its = ids.map(function (id) { return CD.byId[id]; });
    var head = shared ? '<p class="notice">Comparaison partagée. <button type="button" class="lnk" id="cmpKeep">L’enregistrer comme ma comparaison</button></p>' : '';
    if (!its.length) {
      box.innerHTML = head + '<div class="empty"><p><strong>Aucun restaurant à comparer.</strong></p><p>Ajoutez jusqu’à quatre restaurants avec le champ ci-dessus, depuis vos favoris, ou avec le bouton « Comparer » d’une fiche ou d’un résultat.</p></div>';
      return;
    }
    var onlyDiff = $('#cmpDiff').checked, hideEmpty = $('#cmpEmpty').checked, hidden = 0;
    var rows = compareRows(M).map(function (r) {
      var vals = its.map(function (it) { return r[1](it); });
      var keys = vals.map(function (x) { return x ? String(x.v) : '∅'; });
      var differ = its.length > 1 && keys.some(function (k) { return k !== keys[0]; });
      var empty = vals.every(function (x) { return !x; });
      if ((onlyDiff && its.length > 1 && !differ) || (hideEmpty && empty)) { hidden++; return ''; }
      return '<tr class="' + (differ ? 'diff' : '') + '"><th scope="row">' + esc(r[0]) + (differ ? '<span class="sr"> (différent)</span>' : '') + '</th>' + vals.map(function (x, i) {
        if (!x) return '<td class="na">Non renseigné</td>';
        return '<td>' + (x.badge ? '<span class="lvl lvl-' + esc(its[i].halal) + '">' + esc(x.t) + '</span>' : esc(x.t)) + '</td>';
      }).join('') + '</tr>';
    }).join('');
    var th = '<tr><th scope="col"><span class="sr">Critère</span></th>' + its.map(function (it) {
      return '<th scope="col"><a href="' + esc(BASE + (it.page || '')) + '">' + esc(it.name) + '</a><small>' + esc(it.loc || '') + '</small>' +
        (shared ? '' : '<button type="button" class="x" data-cmp="' + esc(it.id) + '" aria-label="Retirer ' + esc(it.name) + ' de la comparaison">×</button>') + '</th>';
    }).join('') + '</tr>';
    box.innerHTML = head + '<div class="cmp-wrap" tabindex="0" role="region" aria-label="Tableau de comparaison, défilable horizontalement"><table class="cmp cmp-' + its.length + '"><caption class="sr">Comparaison de ' + its.length + ' restaurants</caption><thead>' + th + '</thead><tbody>' +
      (rows || '<tr><td colspan="' + (its.length + 1) + '">Aucune différence sur les critères affichés.</td></tr>') + '</tbody></table></div>' +
      '<p class="hint">' + (hidden ? hidden + ' critère' + (hidden > 1 ? 's' : '') + ' masqué' + (hidden > 1 ? 's' : '') + '. ' : '') +
      'Les lignes surlignées diffèrent d’un restaurant à l’autre. Aucune note n’est calculée : Tayyib ne publie pas d’avis, et aucun établissement ne paie pour être mis en avant.</p>';
    var keep = $('#cmpKeep');
    if (keep) keep.addEventListener('click', function () { var ok = store.set('compare', CMP_SHARED); CMP_SHARED = null; history.replaceState(null, '', location.pathname); renderCompare(); syncButtons(); saved(ok, 'Comparaison enregistrée'); });
    var cn = $('#favCmpN'); if (cn) cn.textContent = '(' + cmpList().length + ')';
    syncButtons(); fillFavSelect();
  }

  /* ================= Favoris, collections, import et export ================= */
  var SUGGESTED = ['À tester', 'En famille', 'En couple', 'Près du travail', 'Mes restaurants préférés'];
  function collections() { return store.get('collections', []); }
  function saveCollections(c) { return store.set('collections', c); }
  function cleanName(n) { return String(n || '').replace(/\s+/g, ' ').trim().slice(0, 40); }
  /* Fichier d'export : { app: "tayyib", version: 1, favs: [id…], collections: [{ name, ids }] } */
  function validateImport(obj, byId) {
    if (!obj || typeof obj !== 'object' || obj.app !== 'tayyib' || obj.version !== 1) return { error: 'Ce fichier n’est pas un export de favoris Tayyib.' };
    var idOk = function (x) { return typeof x === 'string' && /^[\w-]{1,40}$/.test(x) && (!byId || byId[x]); };
    if (!Array.isArray(obj.favs) || obj.favs.length > 2000) return { error: 'Liste de favoris illisible.' };
    if (obj.collections != null && (!Array.isArray(obj.collections) || obj.collections.length > 100)) return { error: 'Collections illisibles.' };
    var favs = obj.favs.filter(idOk), cols = [];
    (obj.collections || []).forEach(function (c) {
      var name = cleanName(c && c.name);
      if (name && Array.isArray(c.ids)) cols.push({ name: name, ids: c.ids.filter(idOk).slice(0, 2000) });
    });
    return { favs: favs, collections: cols, skipped: obj.favs.length - favs.length };
  }
  function initFavoris() {
    var list = $('#favList'), tabs = $('#favTabs'), D = null, tab = 'all';
    var params = new URLSearchParams(location.search);
    loadAll().then(function (d) { D = d; showShared(); render(); }).catch(function () { fail(list, LOAD_ERR); });
    function cols() { return collections(); }
    function render() {
      if (!D) return;
      var f = favs().filter(function (id) { return D.byId[id]; }), cs = cols();
      if (tab !== 'all' && !cs.some(function (c) { return c.id === tab; })) tab = 'all';
      tabs.innerHTML = '<button type="button" role="tab" class="chip" aria-selected="' + (tab === 'all') + '" data-tab="all">Tous les favoris (' + f.length + ')</button>' +
        cs.map(function (c) { return '<button type="button" role="tab" class="chip" aria-selected="' + (tab === c.id) + '" data-tab="' + esc(c.id) + '">' + esc(c.name) + ' (' + c.ids.filter(function (id) { return D.byId[id]; }).length + ')</button>'; }).join('');
      $('#favSuggest').innerHTML = SUGGESTED.filter(function (n) { return !cs.some(function (c) { return c.name === n; }); })
        .map(function (n) { return '<button type="button" class="chip" data-suggest="' + esc(n) + '">+ ' + esc(n) + '</button>'; }).join('');
      var cur = tab === 'all' ? null : cs.filter(function (c) { return c.id === tab; })[0];
      var ids = cur ? cur.ids.filter(function (id) { return D.byId[id]; }) : f;
      var head = cur ? '<p class="tf-acts"><button type="button" class="btn" data-del-col="' + esc(cur.id) + '">Supprimer la collection « ' + esc(cur.name) + ' »</button></p>' : '';
      if (!ids.length) {
        list.innerHTML = head + '<div class="empty"><p><strong>' + (cur ? 'Cette collection est vide.' : 'Aucun favori pour l’instant.') + '</strong></p><p>Touchez « Favori » sur une fiche ou un résultat, puis rangez vos adresses dans des collections.</p>' +
          '<p><a class="btn btn-primary" href="' + esc(BASE) + 'recherche/">Chercher une adresse</a></p></div>';
      } else {
        list.innerHTML = head + '<ul class="cards">' + ids.map(function (id) {
          var it = D.byId[id];
          var colBox = cs.length ? '<details class="fav-cols"><summary>Collections</summary>' + cs.map(function (c) {
            return '<label class="chip"><input type="checkbox" data-col="' + esc(c.id) + '" data-id="' + esc(id) + '"' + (c.ids.indexOf(id) !== -1 ? ' checked' : '') + '><span>' + esc(c.name) + '</span></label>';
          }).join('') + '</details>' : '';
          return resultCard(it, D.meta, { extra: colBox });
        }).join('') + '</ul>';
      }
      var cn = $('#favCmpN'); if (cn) cn.textContent = '(' + cmpList().length + ')';
      syncButtons();
    }
    function addCollection(name, ids) {
      name = cleanName(name);
      if (!name) { toast('Donnez un nom à la collection'); return null; }
      var cs = cols();
      if (cs.some(function (c) { return c.name.toLowerCase() === name.toLowerCase(); })) { toast('Cette collection existe déjà'); return null; }
      if (cs.length >= 50) { toast('50 collections au maximum'); return null; }
      var c = { id: 'c' + Date.now().toString(36), name: name, ids: ids || [] };
      cs.push(c); saveCollections(cs); return c;
    }
    tabs.addEventListener('click', function (e) { var b = e.target.closest('[data-tab]'); if (b) { tab = b.getAttribute('data-tab'); render(); } });
    $('#favSuggest').addEventListener('click', function (e) { var b = e.target.closest('[data-suggest]'); if (b) { var c = addCollection(b.getAttribute('data-suggest')); if (c) { tab = c.id; render(); } } });
    $('#favNew').addEventListener('submit', function (e) { e.preventDefault(); var c = addCollection(this.name.value); if (c) { this.name.value = ''; tab = c.id; render(); saved(store.status().persistent, 'Collection créée'); } });
    list.addEventListener('change', function (e) {
      var cb = e.target.closest('[data-col]'); if (!cb) return;
      var cs = cols(), c = cs.filter(function (x) { return x.id === cb.getAttribute('data-col'); })[0], id = cb.getAttribute('data-id');
      if (!c) return;
      var i = c.ids.indexOf(id);
      if (cb.checked && i === -1) c.ids.push(id); else if (!cb.checked && i !== -1) c.ids.splice(i, 1);
      saved(saveCollections(cs), cb.checked ? 'Ajouté à « ' + c.name + ' »' : 'Retiré de « ' + c.name + ' »');
      if (tab !== 'all') render();
      else { var tb = tabs.querySelector('[data-tab="' + c.id + '"]'); if (tb) tb.textContent = c.name + ' (' + c.ids.filter(function (id) { return D.byId[id]; }).length + ')'; }
    });
    list.addEventListener('click', function (e) {
      var b = e.target.closest('[data-del-col]'); if (!b) return;
      var cs = cols().filter(function (c) { return c.id !== b.getAttribute('data-del-col'); });
      saveCollections(cs); tab = 'all'; render(); toast('Collection supprimée (les favoris restent)');
    });
    document.addEventListener('click', function (e) { if (e.target.closest('[data-fav]')) setTimeout(render, 0); });
    $('#favShare').addEventListener('click', function () {
      var cs = cols(), cur = cs.filter(function (c) { return c.id === tab; })[0];
      var ids = (cur ? cur.ids : favs()).filter(function (id) { return D && D.byId[id]; });
      if (!ids.length) { toast('Rien à partager pour l’instant'); return; }
      share(location.origin + location.pathname + '?ids=' + ids.slice(0, 60).join(',') + '&nom=' + encodeURIComponent(cur ? cur.name : 'Mes favoris'), 'Ma sélection Tayyib');
    });
    $('#favExport').addEventListener('click', function () {
      var data = { app: 'tayyib', version: 1, exported: new Date().toISOString(), favs: favs(), collections: cols().map(function (c) { return { name: c.name, ids: c.ids }; }) };
      var url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 1)], { type: 'application/json' }));
      var a = document.createElement('a'); a.href = url; a.download = 'tayyib-favoris.json'; document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 500);
      track('favoris-export');
    });
    $('#favImport').addEventListener('change', function () {
      var file = this.files && this.files[0]; this.value = '';
      if (!file) return;
      if (file.size > 500000) { toast('Fichier trop volumineux'); return; }
      var r = new FileReader();
      r.onload = function () {
        var obj; try { obj = JSON.parse(r.result); } catch (e) { toast('Fichier illisible : ce n’est pas du JSON'); return; }
        var v = validateImport(obj, D && D.byId);
        if (v.error) { toast(v.error); return; }
        var f = favs(); v.favs.forEach(function (id) { if (f.indexOf(id) === -1) f.push(id); }); store.set('favs', f);
        var cs = cols();
        v.collections.forEach(function (c) {
          var ex = cs.filter(function (x) { return x.name.toLowerCase() === c.name.toLowerCase(); })[0];
          if (ex) c.ids.forEach(function (id) { if (ex.ids.indexOf(id) === -1) ex.ids.push(id); });
          else if (cs.length < 50) cs.push({ id: 'c' + Date.now().toString(36) + cs.length, name: c.name, ids: c.ids });
        });
        var ok = store.set('favs', f) && saveCollections(cs); render();
        saved(ok, v.favs.length + ' favori(s) importé(s)' + (v.skipped ? ', ' + v.skipped + ' adresse(s) inconnue(s) ignorée(s)' : ''));
      };
      r.readAsText(file);
    });
    function showShared() {
      var ids = (params.get('ids') || '').split(',').filter(function (x) { return /^[\w-]{1,40}$/.test(x) && D.byId[x]; }).slice(0, 60);
      if (!ids.length) return;
      var name = cleanName(params.get('nom')) || 'Sélection partagée';
      var box = $('#favShared');
      box.innerHTML = '<section class="p-sec"><h2>Sélection partagée : ' + esc(name) + ' <small>' + ids.length + '</small></h2>' +
        '<p class="tf-acts"><button type="button" class="btn btn-primary" id="favKeep">Enregistrer dans mes collections</button></p>' +
        '<ul class="cards">' + ids.map(function (id) { return resultCard(D.byId[id], D.meta); }).join('') + '</ul></section>';
      $('#favKeep').addEventListener('click', function () {
        var c = addCollection(name, ids) || addCollection(name + ' (partagée)', ids);
        if (!c) return;
        var f = favs(); ids.forEach(function (id) { if (f.indexOf(id) === -1) f.push(id); }); store.set('favs', f);
        box.innerHTML = ''; history.replaceState(null, '', location.pathname); tab = c.id; render(); saved(store.status().persistent, 'Sélection enregistrée');
      });
      syncButtons();
    }
  }

  /* ================= Préférences permanentes ================= */
  function initReglages() {
    var form = $('#prefs'), msg = $('#prefsMsg');
    function load() {
      var p = store.get('prefs', {}) || {};
      form.budget.value = p.budget || ''; form.halal.value = p.halal || 'all'; form.radius.value = String(p.radius || 2);
      form.theme.value = store.get('theme', 'auto'); form.noalc.checked = !!p.noalc;
      $all('[name=fam]', form).forEach(function (c) { c.checked = (p.fam || []).indexOf(c.value) !== -1; });
      $all('[name=cuisines]', form).forEach(function (c) { c.checked = (p.cuisines || []).indexOf(c.value) !== -1; });
    }
    function applyTheme(t) {
      if (t === 'light' || t === 'dark') document.documentElement.setAttribute('data-theme', t);
      else document.documentElement.removeAttribute('data-theme');
    }
    load();
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      store.set('prefs', { budget: form.budget.value, halal: form.halal.value, radius: parseFloat(form.radius.value), noalc: form.noalc.checked,
        fam: $all('[name=fam]:checked', form).map(function (c) { return c.value; }), cuisines: $all('[name=cuisines]:checked', form).map(function (c) { return c.value; }) });
      var ok = store.set('theme', form.theme.value); applyTheme(form.theme.value);
      msg.textContent = ok ? 'Préférences enregistrées sur cet appareil.' : 'Préférences appliquées pour cette visite seulement : ce navigateur n’enregistre rien.'; track('reglages');
    });
    $('#prefsReset').addEventListener('click', function () {
      store.del('prefs'); store.set('theme', 'auto'); applyTheme('auto'); load(); msg.textContent = 'Préférences réinitialisées.';
    });
    var stEl = $('#storeState'), ns = $('#noStore'), nc = $('#noCount');
    function showState() {
      var st = store.status();
      if (stEl) stEl.textContent = 'État de l’enregistrement : ' + (st.noStore ? 'désactivé à votre demande, rien n’est conservé.'
        : st.available ? 'actif, vos choix restent sur cet appareil.' : 'impossible sur ce navigateur (navigation privée ou stockage bloqué) : tout est perdu à la fermeture.');
      if (ns) { ns.checked = st.noStore; ns.disabled = !st.available; }
    }
    showState();
    if (ns) ns.addEventListener('change', function () {
      if (ns.checked && !window.confirm('Effacer les données déjà enregistrées et ne plus rien conserver sur cet appareil ?')) { ns.checked = false; return; }
      store.setNoStore(ns.checked); showState(); load(); syncButtons();
      msg.textContent = ns.checked ? 'Plus rien ne sera enregistré sur cet appareil.' : 'L’enregistrement sur cet appareil est réactivé.';
    });
    if (nc && window.TayyibConsent) {
      nc.checked = window.TayyibConsent.noCount();
      nc.addEventListener('change', function () {
        var ok = window.TayyibConsent.setNoCount(nc.checked);
        msg.textContent = (nc.checked ? 'Vos prochaines visites ne seront pas comptées' : 'Vos visites seront comptées') + (ok ? '.' : ', pour cette visite seulement : ce navigateur n’enregistre rien.');
      });
    } else if (nc) { nc.disabled = true; }
    $('#wipeAll').addEventListener('click', function () {
      if (!window.confirm('Effacer favoris, collections, comparaison, historique, préférences et réglages des nouveautés sur cet appareil ?')) return;
      store.wipe();
      applyTheme('auto'); load(); syncButtons(); msg.textContent = 'Toutes vos données locales ont été effacées.';
    });
  }

  /* ================= F05 — Alertes ================= */
  var DEFAULT_ALERTS = { on: true, zone: 'all', loc: '', lat: null, lon: null, radius: 3, cats: [], types: ['nouveau', 'statut', 'certification', 'offre', 'favori', 'evenement'], freq: 'immediat', notify: false, seen: null, last: null };
  function alertSettings() { var s = store.get('alerts', null); return s ? Object.assign({}, DEFAULT_ALERTS, s) : null; }
  function matchAlerts(changes, s, items, ev) {
    var fv = favs(), out = [];
    (changes.items || []).forEach(function (c) {
      var isFavC = fv.indexOf(c.id) !== -1;
      var type = c.t === 'ferme' || c.t === 'infos' || c.t === 'menu' ? (isFavC ? 'favori' : null) : c.t;
      if (isFavC && s.types.indexOf('favori') !== -1) { out.push(c); return; }
      if (!type || s.types.indexOf(type) === -1) return;
      // « Autour de moi » sans position connue : aucune nouveauté (jamais d'élargissement silencieux à toute la zone)
      if (s.zone === 'near' && (s.lat == null || km({ lat: s.lat, lon: s.lon }, c) > s.radius)) return;
      // Quartier ou ville non choisi : aucune nouveauté (jamais d'élargissement à toute la zone)
      if (s.zone === 'loc' && (!s.loc || c.loc !== s.loc)) return;
      if (s.cats.length && !(c.cuisines || []).concat(c.kind ? ['kind:' + c.kind] : []).some(function (x) { return s.cats.indexOf(x) !== -1; })) return;
      out.push(c);
    });
    if (s.types.indexOf('evenement') !== -1) {
      var d = today();
      Object.keys(ev || {}).forEach(function (k) { var e = ev[k]; if (e.from && e.from <= d && (!e.to || e.to >= d)) out.push({ d: e.from, t: 'evenement', name: e.label || k, text: e.text, page: e.guide ? 'guides/' + e.guide + '/' : (k === 'ramadan' ? 'ramadan/' : '') }); });
    }
    return out.sort(function (a, b) { return a.d < b.d ? 1 : -1; });
  }
  var FREQ_DAYS = { immediat: 0, jour: 1, semaine: 7 };
  function alertsBadge() {
    var s = alertSettings();
    var link = $('#navAlerts');
    if (!s || !s.on || !link) return;
    var due = !s.last || (Date.now() - new Date(s.last).getTime()) >= FREQ_DAYS[s.freq] * 864e5;
    if (!due && TOOL !== 'alertes') return;
    Promise.all([getJSON('data/changes.json'), getJSON('data/meta.json')]).then(function (r) {
      var list = matchAlerts(r[0], s, null, r[1].events).filter(function (c) { return !s.seen || c.d > s.seen; });
      if (!list.length) return;
      link.setAttribute('data-count', list.length);
      link.setAttribute('aria-label', 'Plus — ' + list.length + ' nouveauté' + (list.length > 1 ? 's' : '') + ' pour vous');
      if (TOOL !== 'alertes') { s.last = new Date().toISOString(); store.set('alerts', s); }
    }).catch(function () { /* pas de journal publié */ });
  }
  function initAlerts() {
    var form = $('#alerts'), box = $('#alertsResult'), D, CH;
    Promise.all([loadAll(), getJSON('data/changes.json').catch(function () { return { items: [] }; })]).then(function (r) {
      D = r[0]; CH = r[1];
      fillLocSelect(form.loc, D.items);
      var cats = $('#alertCats'), M = D.meta;
      cats.innerHTML = Object.keys(M.kinds).map(function (k) { return chip('kind:' + k, M.kinds[k]); }).join('') +
        Object.keys(M.cuisineFamily).filter(function (c) { return D.items.some(function (it) { return (it.cuisines || []).indexOf(c) !== -1; }); })
          .sort(function (a, b) { return M.cuisines[a].localeCompare(M.cuisines[b], 'fr'); }).map(function (c) { return chip(c, M.cuisines[c]); }).join('');
      load(); render();
    }).catch(function () { fail(box, LOAD_ERR); });
    function chip(v, l) { return '<label class="chip"><input type="checkbox" name="cat" value="' + esc(v) + '"><span>' + esc(l) + '</span></label>'; }
    function load() {
      var s = alertSettings() || DEFAULT_ALERTS;
      form.on.checked = !!(alertSettings() && s.on);
      form.zone.value = s.zone; form.loc.value = s.loc ? 'loc:' + s.loc : ''; form.radius.value = String(s.radius);
      form.freq.value = s.freq;
      $all('[name=type]', form).forEach(function (c) { c.checked = s.types.indexOf(c.value) !== -1; });
      $all('[name=cat]', form).forEach(function (c) { c.checked = s.cats.indexOf(c.value) !== -1; });
      sync();
    }
    function sync() {
      $('#alertNear').hidden = form.zone.value !== 'near';
      $('#alertLoc').hidden = form.zone.value !== 'loc';
      $('#alertBody').classList.toggle('off', !form.on.checked);
    }
    form.addEventListener('change', function (ev) { sync(); if (ev.target.name === 'on' || ev.target.name === 'zone') save(true); });
    form.addEventListener('submit', function (ev) { ev.preventDefault(); save(); });
    $('#alertReset').addEventListener('click', function () {
      store.del('alerts'); toast('Réglages effacés : vous ne recevrez plus d’alertes'); load(); render();
    });
    $('#alertRead').addEventListener('click', function () {
      var s = alertSettings(); if (!s) return;
      s.seen = new Date().toISOString().slice(0, 10) + 'T23:59'; var ok = store.set('alerts', s); render(); saved(ok, 'Tout est marqué comme lu');
    });
    function save(quiet) {
      var prev = alertSettings() || {};
      var s = Object.assign({}, DEFAULT_ALERTS, prev, {
        on: form.on.checked, zone: form.zone.value, loc: form.loc.value.replace(/^loc:/, ''), radius: parseFloat(form.radius.value) || 3,
        freq: form.freq.value, notify: false,
        types: $all('[name=type]:checked', form).map(function (c) { return c.value; }),
        cats: $all('[name=cat]:checked', form).map(function (c) { return c.value; })
      });
      var p = Promise.resolve();
      if (s.zone === 'loc' && !s.loc) {
        var er = $('#alertErr'); if (er) er.textContent = 'Choisissez un quartier ou une ville pour enregistrer ce réglage.';
        return;
      }
      // Ne pas conserver une position devenue inutile, ni demander la localisation pour désactiver le suivi.
      if (!s.on || s.zone !== 'near') { s.lat = null; s.lon = null; }
      if (s.on && s.zone === 'near') p = locate().then(function (h) { s.lat = h.lat; s.lon = h.lon; }, function () {
        // Position refusée : rien n'est enregistré, la zone précédente est conservée (jamais élargie)
        form.zone.value = prev.zone || 'loc'; sync();
        var err = $('#alertErr'); if (err) err.textContent = 'Position refusée ou indisponible : réglages non modifiés. Choisissez une ville, ou autorisez la position puis réessayez.';
        throw 'geo';
      });
      p.then(function () {
        var err = $('#alertErr'); if (err) err.textContent = '';
        var ok = store.set('alerts', s); render(); track('alertes');
        if (!quiet) saved(ok, s.on ? 'Réglages enregistrés' : 'Suivi désactivé');
      }, function () { /* refus de position : déjà signalé */ });
    }
    function render() {
      if (!D) return;
      var s = alertSettings();
      if (!s || !s.on) { box.innerHTML = '<p class="empty">Alertes désactivées. Activez-les et enregistrez vos réglages pour voir les nouveautés qui vous concernent.</p>'; return; }
      var list = matchAlerts(CH, s, D.items, D.meta.events);
      if (!list.length) {
        box.innerHTML = '<p class="empty">Aucune nouveauté ne correspond à vos réglages pour l’instant. La liste est mise à jour chaque lundi.' +
          (CH.since ? ' Suivi des changements depuis le ' + esc(frDate(CH.since)) + '.' : '') + '</p>';
        return;
      }
      var T = D.meta.changeTypes;
      box.innerHTML = '<ul class="alist">' + list.slice(0, 80).map(function (c) {
        var it = D.byId[c.id], fresh = !s.seen || c.d > s.seen;
        var href = c.page ? BASE + c.page : it && it.page ? BASE + it.page : null;
        var detail = c.text || (c.t === 'statut' || c.t === 'certification' ? (D.meta.levels[c.from] || c.from) + ' → ' + (D.meta.levels[c.to] || c.to) : c.t === 'offre' && c.offer ? c.offer : c.fields ? c.fields.join(', ') : '');
        return '<li class="' + (fresh ? 'fresh' : '') + '"><span class="kicker">' + esc(T[c.t] || c.t) + ' · ' + esc(frDate(c.d)) + '</span>' +
          (href ? '<a href="' + esc(href) + '">' + esc(c.name) + '</a>' : '<strong>' + esc(c.name) + '</strong>') +
          (detail ? '<small>' + esc(detail) + '</small>' : '') + '</li>';
      }).join('') + '</ul>';
    }
  }

  /* ================= Espace Ramadan : offres expirées masquées côté navigateur ================= */
  function hideExpired() {
    var d = today();
    // Statut vérifié arrivé à échéance depuis la génération de la page : affiché « non vérifié » tout de suite
    $all('[data-halal-expires]').forEach(function (el) {
      if (d > el.getAttribute('data-halal-expires')) {
        el.className = 'lvl lvl-non_verifie';
        el.textContent = el.getAttribute('data-expired-label') || 'Non vérifié';
        el.title = 'Vérification arrivée à échéance le ' + frDate(el.getAttribute('data-halal-expires'));
      }
    });
    $all('[data-verified-until]').forEach(function (el) {
      if (d > el.getAttribute('data-verified-until')) { var t = el.getAttribute('data-expired-text'); if (t) el.textContent = t; else el.hidden = true; }
    });
    $all('[data-expiry-note]').forEach(function (el) { if (d > el.getAttribute('data-expiry-note')) el.hidden = false; });
    $all('[data-to]').forEach(function (el) { if (el.getAttribute('data-to') && el.getAttribute('data-to') < d && el.classList.contains('offer')) el.hidden = true; });
    $all('[data-window-from]').forEach(function (el) {
      var f = el.getAttribute('data-window-from'), t = el.getAttribute('data-window-to');
      el.hidden = !((!f || f <= d) && (!t || t >= d));
    });
    $all('.iftar tr[data-day]').forEach(function (tr) { if (tr.getAttribute('data-day') === d) tr.classList.add('today'); });
  }

  /* ---------- démarrage ---------- */
  /* ---------- partage : API native si disponible, sinon copie du lien ---------- */
  function share(url, title) {
    if (navigator.share) { navigator.share({ title: title || 'Tayyib', url: url }).catch(function () { /* partage annulé */ }); return; }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(function () { toast('Lien copié'); }, function () { window.prompt('Copiez ce lien :', url); });
    } else window.prompt('Copiez ce lien :', url);
  }
  function openAt(it, when) {
    if (!it._week || !H) return null;
    return H.status(it._week, when ? { day: when.day, min: when.min } : H.parisNow());
  }
  var LEVEL_ORDER = ['certification', 'fournisseurs', 'declare', 'partiel', 'non_verifie', 'contradictoire'];
  var FAMILY_LABEL = { chaiseHaute: 'Chaises hautes', menuEnfant: 'Menu enfant', tableLanger: 'Table à langer', poussette: 'Accès poussette', jeux: 'Espace de jeux',
    grandesTables: 'Grandes tables', parking: 'Parking', calme: 'Ambiance calme', groupes: 'Réservation de groupe', pmr: 'Accessibilité PMR' };
  var API = {
    BASE: BASE, VERIFIED: VERIFIED, FAMILY_KEYS: FAMILY_KEYS, FAMILY_LABEL: FAMILY_LABEL,
    LEVEL_RANK: function (l) { var i = LEVEL_ORDER.indexOf(l); return i === -1 ? 9 : i; },
    loadAll: loadAll, getJSON: getJSON, resultCard: resultCard, findDishes: findDishes, dishMatches: dishMatches, budgetFit: budgetFit, lev: lev,
    openAt: openAt, allHalal: allHalal, alcoholInfo: alcoholInfo, km: km, distTxt: distTxt, locate: locate, here: function () { return here; },
    store: store, esc: esc, syncButtons: syncButtons, track: track, share: share, toast: toast,
    famOk: function (it, k) { return famInfo(it, k).ok; }
  };
  if (HAS_DOM) window.Tayyib = API;

  /* Fiche : bouton Partager, et distance seulement si la position est déjà autorisée (aucune demande) */
  function initFiche() {
    $all('[data-share]').forEach(function (b) {
      b.hidden = false;
      b.addEventListener('click', function () { share(location.href, b.getAttribute('data-share') + ' — Tayyib'); track('partage'); });
    });
    var d = $('[data-dist]');
    if (d && navigator.permissions && navigator.geolocation) {
      navigator.permissions.query({ name: 'geolocation' }).then(function (st) {
        if (st.state !== 'granted') return;
        locate().then(function (h) {
          var c = d.getAttribute('data-dist').split(',').map(Number);
          d.textContent = ' · à ' + distTxt(km(h, { lat: c[0], lon: c[1] })) + ' de vous'; d.hidden = false;
        }, function () {});
      }, function () {});
    }
  }

  if (HAS_DOM) {
    if (TOOL === 'fiche') initFiche();
    hideExpired();
    syncButtons();
    alertsBadge();
    storeNotice();
    var init = { eat: initEat, budget: initBudget, plats: initPlats, comparer: initCompare, alertes: initAlerts, favoris: initFavoris }[TOOL];
    if (init) init();
    // Réglages : après consent.js (chargé en dernier), pour proposer « Ne pas compter mes visites »
    if (TOOL === 'reglages') { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initReglages); else initReglages(); }
  }

  /* Bandeau exact si l'appareil n'enregistre rien ou si une donnée locale était illisible */
  function storeNotice() {
    function show(kind) {
      var el = document.getElementById('storeNotice');
      if (!el) {
        el = document.createElement('p'); el.id = 'storeNotice'; el.className = 'store-notice'; el.setAttribute('role', 'status');
        var main = document.getElementById('contenu'); (main || document.body).insertBefore(el, (main || document.body).firstChild);
      }
      el.textContent = kind === 'corrupted' ? 'Une donnée enregistrée sur cet appareil était illisible ; elle a été effacée.'
        : kind === 'nostore' ? 'Mode sans enregistrement activé (Réglages) : rien n’est conservé sur cet appareil.'
        : 'Mode temporaire : ce navigateur n’autorise pas l’enregistrement. Favoris et réglages seront perdus à la fermeture de la page.';
    }
    var st = store.status();
    if (st.corrupted.length) show('corrupted'); else if (st.noStore) show('nostore'); else if (!st.available) show('memory');
    store.on(function (type) { if (type === 'corrupted' || type === 'mode' && store.status().noStore || (type === 'memory' && !document.getElementById('storeNotice'))) show(type === 'mode' ? 'nostore' : type); });
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = Object.assign({}, API, { validateImport: validateImport, norm: norm, priceOf: priceOf, parseBudget: parseBudget, parseGuests: parseGuests });
})();
