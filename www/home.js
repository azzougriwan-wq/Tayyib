/* Page d'accueil du site : recherche « Quoi ? Où ? » et restaurants ouverts maintenant.
   Les données d'aiguillage (pages des villes et cuisines) sont écrites dans la page par scripts/build_seo.py. */
(function () {
  'use strict';
  var D;
  try { D = JSON.parse(document.getElementById('home-data').textContent); } catch (e) { return; }
  var H = window.TayyibHours;
  var BASE = D.base || '/';
  var items = null;
  var userPos = null;

  function $(id) { return document.getElementById(id); }
  function norm(s) {
    return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/\s+/g, ' ').trim();
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function go(path) { location.href = BASE + path; }

  /* ---------- Données (même fichier que l'appli) ---------- */
  var dataPromise = null;
  function loadData() {
    if (!dataPromise) {
      dataPromise = fetch(BASE + 'data/restaurants.json', { cache: 'no-cache' })
        .then(function (r) { return r.json(); })
        .then(function (j) { items = j.items || []; return items; })
        .catch(function () { items = []; return items; });
    }
    return dataPromise;
  }

  /* ---------- Recherche ---------- */
  var q = $('hq'), where = $('ho'), sugg = $('hsugg'), form = $('hsearch');
  var chosen = null;

  function cuisineFor(text) {
    var t = norm(text);
    if (!t) return null;
    for (var i = 0; i < D.cuisines.length; i++) {
      var c = D.cuisines[i];
      var words = [c.label].concat(c.syn || []);
      for (var j = 0; j < words.length; j++) {
        var w = norm(words[j]);
        if (w === t || w.indexOf(t) === 0 || (t.length > 3 && t.indexOf(w) >= 0)) return c;
      }
    }
    return null;
  }

  function renderSugg() {
    var t = norm(q.value);
    chosen = null;
    if (t.length < 2) { sugg.hidden = true; sugg.innerHTML = ''; return; }
    var out = [];
    D.cuisines.forEach(function (c) {
      var words = [c.label].concat(c.syn || []);
      if (words.some(function (w) { return norm(w).indexOf(t) >= 0; })) out.push({ type: 'c', c: c, label: c.label });
    });
    out = out.slice(0, 3);
    (items || []).forEach(function (it) {
      if (out.length < 8 && norm(it.name).indexOf(t) >= 0) out.push({ type: 'r', it: it, label: it.name });
    });
    if (t.length >= 3) out.push({ type: 'p', label: q.value.trim() });
    if (!out.length) { sugg.hidden = true; sugg.innerHTML = ''; return; }
    sugg.innerHTML = out.map(function (o, i) {
      var sub = o.type === 'c' ? 'Type de cuisine' : o.type === 'p' ? 'Chercher ce plat sur les cartes' : esc(o.it.loc || '');
      return '<li role="option"><button type="button" data-i="' + i + '"><strong>' + esc(o.label) + '</strong><small>' + sub + '</small></button></li>';
    }).join('');
    sugg._opts = out;
    sugg.hidden = false;
  }

  function route() {
    var o = chosen;
    var nq = norm(q.value);
    if (!o && nq.indexOf('gastro') === 0 && D.sel && D.sel['tables-gastronomiques']) { go(D.sel['tables-gastronomiques']); return; }
    if (o && o.type === 'r' && o.it.page) { go(o.it.page); return; }
    if (o && o.type === 'p') { go('plats/?q=' + encodeURIComponent(o.label)); return; }
    var c = o && o.type === 'c' ? o.c : cuisineFor(q.value);
    var w = where.value, lk = w.indexOf('l:') === 0 ? w.slice(2) : '', dk = w.indexOf('d:') === 0 ? w.slice(2) : '';
    if (c && lk) { go(D.cl[lk + '|' + c.k] || D.locs[lk]); return; }
    if (c) { go(c.page); return; }
    if (lk && D.locs[lk]) { go(D.locs[lk]); return; }
    if (dk && D.deps[dk]) { go(D.deps[dk]); return; }
    var text = q.value.trim();
    go('carte/' + (text ? '?q=' + encodeURIComponent(text) : ''));
  }

  if (form && q && where && sugg) {
    q.addEventListener('focus', loadData);
    q.addEventListener('input', function () { loadData().then(renderSugg); });
    sugg.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-i]');
      if (!b) return;
      chosen = sugg._opts[+b.getAttribute('data-i')];
      q.value = chosen.label;
      sugg.hidden = true;
      if (chosen.type === 'r' || chosen.type === 'p') route();
      else where.focus();
    });
    document.addEventListener('click', function (e) { if (!form.contains(e.target)) sugg.hidden = true; });
    q.addEventListener('keydown', function (e) { if (e.key === 'Escape') sugg.hidden = true; });
    form.addEventListener('submit', function (e) { e.preventDefault(); route(); });
  }

  /* ---------- Ouverts maintenant ---------- */
  var list = $('openList'), count = $('openCount'), nearBtn = $('near');

  function km(a, b) {
    var r = Math.PI / 180, dLa = (b.lat - a.lat) * r, dLo = (b.lon - a.lon) * r;
    var h = Math.sin(dLa / 2) * Math.sin(dLa / 2) + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLo / 2) * Math.sin(dLo / 2);
    return 12742 * Math.asin(Math.sqrt(h));
  }
  function fmtDist(d) { return d < 1 ? Math.round(d * 100) * 10 + ' m' : d.toFixed(1).replace('.', ',') + ' km'; }

  function openNow() {
    if (!H) return [];
    var now = H.parisNow(), out = [];
    items.forEach(function (it) {
      if (!it.oh) return;
      var w = H.parse(it.oh);
      var st = w && H.status(w, now);
      if (st && st.open) out.push({ it: it, st: st });
    });
    return out;
  }

  function cardHtml(o) {
    var it = o.it, st = o.st;
    var until = st.allDay ? 'ouvert 24 h/24' : (st.until != null ? 'ferme à ' + H.fmt(st.until) : 'ouvert');
    var meta = (it.cuisines || []).filter(function (c) { return c !== 'autre'; })
      .map(function (c) { return D.short[c] || c; }).join(', ');
    var where = it.addr ? it.addr + (it.loc ? ', ' + it.loc : '') : (it.loc || '');
    return '<li class="card"><a class="card-name" href="' + esc(BASE + it.page) + '">' + esc(it.name) + '</a>' +
      (meta ? '<p class="card-meta">' + esc(meta) + '</p>' : '') +
      '<p class="card-line"><span>' + esc(where) + (o.d != null ? ' · <strong>' + fmtDist(o.d) + '</strong>' : '') + '</span></p>' +
      '<p class="card-open"><span class="dot"></span>' + esc(until) + '</p></li>';
  }

  function renderOpen() {
    var open = openNow();
    if (!open.length) {
      count.textContent = 'Aucun restaurant de la liste n’indique être ouvert à cette heure-ci.';
      list.innerHTML = '';
      return;
    }
    if (userPos) {
      open.forEach(function (o) { o.d = km(userPos, o.it); });
      open.sort(function (a, b) { return a.d - b.d; });
    } else {
      // Fiches les plus complètes d'abord, puis un peu de variété à chaque visite
      open.forEach(function (o) { o.r = (o.it.type === 'restaurant' ? 1.5 : 0) + (o.it.gastro ? 2 : 0) + (o.it.addr ? 2 : 0) + (o.it.phone || o.it.website ? 1 : 0) + Math.random() * 1.5; });
      open.sort(function (a, b) { return b.r - a.r; });
    }
    count.textContent = open.length + (open.length > 1 ? ' restaurants ouverts' : ' restaurant ouvert') +
      ' en ce moment' + (userPos ? ', les plus proches d’abord.' : '.');
    list.innerHTML = open.slice(0, 8).map(cardHtml).join('');
  }

  if (list && count) {
    loadData().then(function () {
      if (!items.length) { count.textContent = 'Liste indisponible pour le moment.'; return; }
      renderOpen();
    });
  }
  if (nearBtn) {
    nearBtn.addEventListener('click', function () {
      if (!navigator.geolocation) { count.textContent = 'Position indisponible sur cet appareil.'; return; }
      nearBtn.disabled = true;
      count.textContent = 'Recherche de ta position…';
      navigator.geolocation.getCurrentPosition(function (p) {
        userPos = { lat: p.coords.latitude, lon: p.coords.longitude };
        nearBtn.disabled = false;
        loadData().then(renderOpen);
      }, function () {
        nearBtn.disabled = false;
        count.textContent = 'Position indisponible. Vérifie que la localisation est autorisée.';
      }, { enableHighAccuracy: false, timeout: 10000, maximumAge: 120000 });
    });
  }
})();

/* Bandeau d'événement (ramadan…) : affiché seulement pendant sa période */
(function () {
  var today = new Date().toISOString().slice(0, 10);
  Array.prototype.forEach.call(document.querySelectorAll('.event[data-from]'), function (el) {
    var from = el.getAttribute('data-from'), to = el.getAttribute('data-to');
    if ((!from || today >= from) && (!to || today <= to)) el.hidden = false;
  });
})();
