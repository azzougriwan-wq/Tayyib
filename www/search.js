/* Recherche universelle de Tayyib : un seul champ pour un restaurant, un plat, une cuisine, un lieu,
   un budget, un moment ou un commerce. « Couscous à Paris 19 », « burger halal moins de 15 euros »,
   « japonais ouvert ce soir », « boucherie à Saint-Denis », « marocain pour six personnes ».
   Règles : un plat n'est jamais déduit d'une cuisine ; aucun critère n'est élargi sans l'utilisateur ;
   chaque critère compris est affiché et peut être retiré. Utilise l'API exposée par tools.js (window.Tayyib). */
(function () {
  'use strict';
  var HAS_DOM = typeof document !== 'undefined';
  var T = HAS_DOM ? window.Tayyib : null;

  function norm(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
      .replace(/œ/g, 'oe').replace(/æ/g, 'ae').replace(/[^a-z0-9]+/g, ' ').trim();
  }
  var NUM = { un: 1, une: 1, deux: 2, trois: 3, quatre: 4, cinq: 5, six: 6, sept: 7, huit: 8, neuf: 9, dix: 10, onze: 11, douze: 12, quinze: 15, vingt: 20 };
  var DAYS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'];
  var STOP = ['restaurant', 'restaurants', 'resto', 'restos', 'halal', 'un', 'une', 'des', 'du', 'de', 'd', 'le', 'la', 'les', 'l', 'et', 'ou', 'a', 'au', 'aux',
    'en', 'pour', 'avec', 'je', 'veux', 'cherche', 'trouver', 'manger', 'bon', 'bonne', 'bons', 'meilleur', 'meilleurs', 'meilleure', 'pas', 'plus', 'tres',
    'cuisine', 'quartier', 'dans', 'sur', 'vers', 'pres', 'autour', 'proche', 'chez', 'qui', 'est', 'sont', 'type', 'ville', 'arrondissement', 'paris'];

  /* ---------- index : lieux, cuisines, commerces ---------- */
  function buildIndex(items, M) {
    var places = {}, idx = { places: [], cuisines: [], kinds: [], names: [] };
    items.forEach(function (it) { if (it.loc) places[it.loc] = (places[it.loc] || 0) + 1; });
    Object.keys(places).forEach(function (label) {
      var n = norm(label), al = [n];
      var m = /^paris (\d+)(?:er|e)$/.exec(n);
      if (m) {
        var a = m[1];
        al = al.concat(['paris ' + a, 'paris ' + a + 'eme', 'paris ' + a + 'e', a + 'e', a + 'eme', a + 'er', a + ' eme',
          '750' + (a.length === 1 ? '0' + a : a), a + 'e arrondissement', a + 'eme arrondissement']);
      }
      idx.places.push({ label: label, aliases: al, n: places[label], arr: !!m });
    });
    idx.places.push({ label: 'Paris', aliases: ['paris intra muros', 'tout paris'], dep: '75', n: 0 });
    var dishForms = {};
    Object.keys(M.plats || {}).forEach(function (k) {
      var d = M.plats[k];
      [d.label].concat(d.syn || [], d.variants || []).forEach(function (f) { dishForms[norm(f)] = k; });
    });
    Object.keys(M.cuisineFamily || {}).forEach(function (c) {
      var lab = norm(M.cuisines[c]), al = [lab];
      if (/e$/.test(lab)) al.push(lab.slice(0, -1));
      if (!/s$/.test(lab)) al.push(lab + 's');
      (M.cuisineSyn && M.cuisineSyn[c] || []).forEach(function (sy) { var x = norm(sy); if (!dishForms[x]) al.push(x); });
      idx.cuisines.push({ key: c, label: M.cuisines[c], aliases: al.filter(function (x) { return x.length > 2 && !dishForms[x]; }) });
    });
    idx.kinds = [{ key: 'boucherie', aliases: ['boucherie', 'boucheries', 'boucher', 'viande halal'] },
      { key: 'boulangerie', aliases: ['boulangerie', 'boulangeries', 'patisserie', 'patisseries', 'boulanger', 'viennoiseries'] },
      { key: 'traiteur', aliases: ['traiteur', 'traiteurs', 'buffet a emporter'] }];
    idx.dishForms = dishForms;
    return idx;
  }

  /* Retire une expression trouvée du texte restant (mot entier) */
  function take(state, alias) {
    var t = ' ' + state.rest + ' ', a = ' ' + alias + ' ';
    var i = t.indexOf(a);
    if (i === -1) return false;
    state.rest = (t.slice(0, i) + ' ' + t.slice(i + a.length)).replace(/\s+/g, ' ').trim();
    return true;
  }
  function longest(state, list) {
    var best = null;
    list.forEach(function (o) { o.aliases.forEach(function (al) {
      if ((' ' + state.rest + ' ').indexOf(' ' + al + ' ') !== -1 && (!best || al.length > best.al.length)) best = { o: o, al: al };
    }); });
    if (best) take(state, best.al);
    return best && best.o;
  }

  /* ---------- analyse de la requête ---------- */
  function parse(text, idx, M, now) {
    var st = { rest: ' ' + norm(text) + ' ' }, q = { raw: text, attrs: {} };
    st.rest = st.rest.trim();
    var m;
    // Budget
    if ((m = /(?:^| )(?:moins de|max|maximum|jusqu a|pas plus de|sous|budget|a) (\d+(?: \d+)?) ?(?:e|eur|euro|euros)?(?= |$)/.exec(st.rest)) && /moins|max|jusqu|pas plus|sous|budget|euro|eur| e$/.test(m[0] + ' ' + st.rest.slice(m.index + m[0].length, m.index + m[0].length + 6))) {
      q.budget = { lo: 0, hi: parseFloat(m[1].replace(' ', '.')) }; st.rest = st.rest.replace(m[0], ' ');
    } else if ((m = /(?:^| )(\d+) ?(?:e|eur|euro|euros)(?= |$)/.exec(st.rest))) {
      q.budget = { lo: 0, hi: +m[1] }; st.rest = st.rest.replace(m[0], ' ');
    } else if (take(st, 'pas cher') || take(st, 'petit budget') || take(st, 'petits prix')) q.budget = { lo: 0, hi: 15, approx: true };
    // Nombre de personnes
    if ((m = /(?:^| )(?:pour |a )?(\d+|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|vingt) ?(?:personnes|personne|pers|convives|couverts)(?= |$)/.exec(st.rest)) ||
        (m = /(?:^| )pour (\d+|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|vingt)(?= |$)/.exec(st.rest))) {
      var n = NUM[m[1]] || parseInt(m[1], 10);
      if (n >= 1 && n <= 60) { q.people = n; st.rest = st.rest.replace(m[0], ' '); }
    }
    // Moment
    var day = null, slot = null;
    DAYS.forEach(function (d, i) { if (take(st, d)) day = i; });
    if (take(st, 'demain')) day = 'demain';
    if (take(st, 'ce soir') || take(st, 'soir')) slot = 20 * 60;
    else if (take(st, 'ce midi') || take(st, 'midi') || take(st, 'dejeuner')) slot = 12 * 60 + 30;
    if ((m = /(?:^| )(?:a |vers )?(\d{1,2}) ?h ?(\d{2})?(?= |$)/.exec(st.rest))) { slot = (+m[1] % 24) * 60 + (+(m[2] || 0)); st.rest = st.rest.replace(m[0], ' '); }
    var nowWords = take(st, 'ouvert maintenant') || take(st, 'ouverts maintenant') || take(st, 'maintenant') || take(st, 'tout de suite');
    var openWord = take(st, 'ouvert') || take(st, 'ouverts') || take(st, 'ouverte');
    if (day !== null || slot !== null) {
      var base = now || { day: 0, min: 0 };
      var dd = day === 'demain' ? (base.day + 1) % 7 : day === null ? base.day : day;
      q.when = { day: dd, min: slot === null ? (dd === base.day ? base.min : 12 * 60 + 30) : slot,
        label: (day === 'demain' ? 'demain' : day !== null ? DAYS[day] : "aujourd'hui") + (slot !== null ? ' à ' + Math.floor(slot / 60) + 'h' + (slot % 60 ? String(slot % 60).padStart(2, '0') : '') : '') };
    } else if (nowWords || openWord) q.when = { now: true, label: 'ouvert maintenant' };
    // Critères
    if (take(st, 'sans alcool')) q.attrs.noalc = true;
    if (take(st, 'halal verifie') || take(st, 'certifie') || take(st, 'certification') || take(st, 'verifie')) q.attrs.verified = true;
    if (take(st, 'tout halal') || take(st, '100 halal') || take(st, '100 pourcent halal')) q.attrs.allHalal = true;
    if (take(st, 'terrasse') || take(st, 'en terrasse')) q.attrs.terrace = true;
    if (take(st, 'livraison') || take(st, 'livre') || take(st, 'livrer')) q.attrs.delivery = true;
    if (take(st, 'a emporter') || take(st, 'emporter')) q.attrs.takeaway = true;
    if (take(st, 'familial') || take(st, 'familiale') || take(st, 'en famille') || take(st, 'famille') || take(st, 'enfants') || take(st, 'enfant')) q.attrs.family = true;
    if (take(st, 'vegetarien') || take(st, 'vegetarienne') || take(st, 'vegan') || take(st, 'vege')) q.attrs.veg = true;
    if (take(st, 'gastronomique') || take(st, 'gastro')) q.attrs.gastro = true;
    if (take(st, 'autour de moi') || take(st, 'pres de moi') || take(st, 'a proximite') || take(st, 'proche de moi')) q.near = true;
    // Commerce, lieu, cuisine, plat
    var k = longest(st, idx.kinds); if (k) q.kind = k.key;
    var aroundMatch = /(?:^| )(?:pres de|autour de|a cote de|vers|proche de|pres du|pres des|autour du) (.+)$/.exec(st.rest);
    var pl = longest(st, idx.places);
    if (pl) q.place = pl;
    else if (aroundMatch) { q.around = aroundMatch[1].trim(); st.rest = st.rest.slice(0, aroundMatch.index).trim(); }
    var cu = longest(st, idx.cuisines); if (cu) q.cuisine = cu.key;
    var words = st.rest.split(' ').filter(function (w) { return w && STOP.indexOf(w) === -1; });
    st.rest = words.join(' ');
    if (st.rest && T) {
      var found = T.findDishes(st.rest, M);
      if (found.length && found[0].score <= 3) {
        q.dishes = found.filter(function (f) { return f.score === found[0].score; }).map(function (f) { return f.key; });
        var forms = [];
        q.dishes.forEach(function (d) { forms = forms.concat([M.plats[d].label].concat(M.plats[d].syn || [], M.plats[d].variants || []).map(norm)); });
        st.rest = st.rest.split(' ').filter(function (w) { return !forms.some(function (f) { return (' ' + f + ' ').indexOf(' ' + w + ' ') !== -1; }) && !q.dishes.some(function (d) { return T.lev(w, norm(M.plats[d].label), 2) <= 2; }); }).join(' ');
      }
    }
    if (st.rest) q.name = st.rest;
    return q;
  }

  /* ---------- critères : test, libellé, raison ---------- */
  function criteria(q, D, ctx) {
    var M = D.meta, out = [];
    if (q.kind) out.push({ key: 'kind', label: M.kinds[q.kind], test: function (it) { return it.kind === q.kind; } });
    else if (!q.name) out.push({ key: 'resto', hidden: true, test: function (it) { return !it.kind; } });
    if (q.place) {
      var pl = q.place;
      out.push({ key: 'place', label: pl.dep ? 'Paris' : pl.label, test: pl.dep ? function (it) { return it.dep === pl.dep; } : function (it) { return it.loc === pl.label; } });
    }
    if ((q.near || q.around) && ctx.center) {
      out.push({ key: q.near ? 'near' : 'around', label: (q.near ? 'Autour de moi' : 'Autour de ' + ctx.centerLabel) + ' (' + String(ctx.radius).replace('.', ',') + ' km)',
        test: function (it) { return T.km(ctx.center, it) <= ctx.radius; }, why: function (it) { return 'À ' + T.distTxt(T.km(ctx.center, it)); } });
    }
    if (q.cuisine) out.push({ key: 'cuisine', label: M.cuisines[q.cuisine], test: function (it) { return (it.cuisines || []).indexOf(q.cuisine) !== -1; } });
    if (q.dishes) {
      out.push({ key: 'dish', label: q.dishes.map(function (d) { return M.plats[d].label; }).join(' ou '),
        test: function (it) { return q.dishes.some(function (d) { return T.dishMatches(it, d, M).length; }); },
        why: function (it) {
          var m = []; q.dishes.forEach(function (d) { m = m.concat(T.dishMatches(it, d, M)); });
          var SRC = { carte: 'sur la carte', specialite: 'spécialité citée', osm: 'étiquette OpenStreetMap' };
          return 'Plat identifié : ' + m.slice(0, 2).map(function (x) { return x.name + ' (' + SRC[x.src] + ')'; }).join(', ');
        } });
    }
    if (q.budget) {
      var lo = q.budget.lo, hi = q.budget.hi;
      out.push({ key: 'budget', label: (q.budget.approx ? 'Petit budget (≤ ' : '≤ ') + hi + ' € par personne' + (q.budget.approx ? ')' : ''),
        test: function (it) { var b = T.budgetFit(it, lo, hi); return b === 'moyen' || b === 'menu' || b === 'estime'; },
        why: function (it) { var b = T.budgetFit(it, lo, hi); return b === 'moyen' ? 'Prix moyen vérifié' : b === 'menu' ? 'Menu en cours dans votre budget' : 'Budget estimé, à confirmer'; } });
    }
    if (q.people) {
      var n = q.people;
      if (n >= 6) out.push({ key: 'people', label: n + ' personnes : réservation possible', test: function (it) { return it.reservation === true || T.famOk(it, 'groupes') || T.famOk(it, 'grandesTables'); } });
      else out.push({ key: 'people', label: n + ' personne' + (n > 1 ? 's' : ''), hidden: true, test: function () { return true; } });
    }
    if (q.when) {
      out.push({ key: 'when', label: q.when.now ? 'Ouvert maintenant' : 'Ouvert ' + q.when.label,
        test: function (it) { var s = T.openAt(it, q.when.now ? null : q.when); return !!(s && s.open); },
        why: function () { return 'Ouvert ' + (q.when.now ? 'maintenant' : q.when.label) + ' selon ses horaires OpenStreetMap'; } });
    }
    var A = q.attrs;
    if (A.verified) out.push({ key: 'verified', label: 'Halal vérifié par Tayyib', test: function (it) { return T.VERIFIED.indexOf(it.halal) !== -1; } });
    if (A.allHalal) out.push({ key: 'allHalal', label: 'Tout halal (vérifié ou déclaré)', test: function (it) { var a = T.allHalal(it); return a === 'verifie' || a === 'declare'; } });
    if (A.noalc) out.push({ key: 'noalc', label: 'Sans alcool confirmé', test: function (it) { var a = T.alcoholInfo(it); return a.value === false && (a.nature === 'verifie' || a.nature === 'declare'); } });
    if (A.terrace) out.push({ key: 'terrace', label: 'Terrasse', test: function (it) { return it.terrace === true; } });
    if (A.delivery) out.push({ key: 'delivery', label: 'Livraison', test: function (it) { return it.delivery === true; } });
    if (A.takeaway) out.push({ key: 'takeaway', label: 'À emporter', test: function (it) { return it.takeaway === true; } });
    if (A.veg) out.push({ key: 'veg', label: 'Options végétariennes', test: function (it) { return !!it.veg; } });
    if (A.gastro) out.push({ key: 'gastro', label: 'Table gastronomique', test: function (it) { return it.gastro === true; } });
    if (A.family) out.push({ key: 'family', label: 'Au moins un équipement familles renseigné', test: function (it) { return T.FAMILY_KEYS.some(function (k) { return T.famOk(it, k); }); },
      why: function (it) { return 'Équipements renseignés : ' + T.FAMILY_KEYS.filter(function (k) { return T.famOk(it, k); }).map(function (k) { return T.FAMILY_LABEL[k].toLowerCase(); }).join(', '); } });
    if (q.name) {
      var nq = norm(q.name);
      out.push({ key: 'name', label: '« ' + q.name + ' »', test: function (it) {
        var n = norm(it.name);
        return n.indexOf(nq) !== -1 || nq.split(' ').every(function (w) { return n.split(' ').some(function (t) { return t === w || (w.length >= 4 && T.lev(w, t, 1) <= 1); }); });
      } });
    }
    return out;
  }

  /* ---------- géocodage d'un lieu (Géoplateforme IGN, service public gratuit) ---------- */
  function geocode(text) {
    var u = 'https://data.geopf.fr/geocodage/search?limit=1&lat=48.8566&lon=2.3522&q=' + encodeURIComponent(text);
    function one(index) {
      return fetch(u + '&index=' + index).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (j) { var f = (j.features || [])[0]; return f ? { lat: f.geometry.coordinates[1], lon: f.geometry.coordinates[0], label: f.properties.label || f.properties.name || text, score: f.properties.score || 0 } : null; });
    }
    return Promise.all([one('poi').catch(function () { return null; }), one('address').catch(function () { return null; })]).then(function (r) {
      var best = r.filter(Boolean).sort(function (a, b) { return b.score - a.score; })[0];
      if (!best) throw new Error('introuvable');
      if (T.km(best, { lat: 48.8566, lon: 2.3522 }) > 30) throw new Error('hors zone');
      return best;
    });
  }

  /* ---------- historique local ---------- */
  function searchHistory() { return T.store.get('history', []); }
  function remember(qtext) {
    if (!qtext) return;
    var h = searchHistory().filter(function (x) { return x !== qtext; });
    h.unshift(qtext); T.store.set('history', h.slice(0, 8));
  }

  /* ---------- autocomplétion accessible (motif combobox) ---------- */
  function combobox(input, list, D, idx, onPick, dishOnly) {
    var opts = [], active = -1;
    input.setAttribute('role', 'combobox'); input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-expanded', 'false'); input.setAttribute('aria-controls', list.id);
    function close() { list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); active = -1; }
    function render() {
      var t = norm(input.value), M = D.meta;
      opts = [];
      function add(o) { if (!opts.some(function (x) { return x.label === o.label && x.type === o.type; })) opts.push(o); }
      var matches = function (s) { return !t || norm(s).indexOf(t) !== -1; };
      if (!t && !dishOnly) searchHistory().slice(0, 3).forEach(function (h) { add({ type: 'Récent', label: h, q: h }); });
      if (!dishOnly) {
        if (t) D.items.filter(function (it) { return matches(it.name); }).sort(function (a,b) {
          return (norm(a.name).indexOf(t) === 0 ? 0 : 1) - (norm(b.name).indexOf(t) === 0 ? 0 : 1);
        }).slice(0,4).forEach(function (it) {
          add({ type: it.loc || 'Restaurant', label: it.name, href: T.BASE + (it.page || 'carte/#r-' + it.id) });
        });
        idx.cuisines.filter(function (c) { return matches(c.label) || c.aliases.some(matches); }).slice(0,4).forEach(function (c) {
          var n = D.items.filter(function (it) { return (it.cuisines || []).indexOf(c.key) !== -1; }).length;
          var slug = Object.keys(M.cuisinePages || {}).find(function (k) { return M.cuisinePages[k] === c.label; });
          if (n && slug) add({ type: 'Cuisine · ' + n, label: c.label, href: T.BASE + 'halal/' + slug + '/' });
        });
        if (t) idx.places.filter(function (p) { return p.n && (matches(p.label) || p.aliases.some(matches)); }).slice(0,3)
          .forEach(function (p) { add({ type: 'Lieu · ' + p.n, label: p.label, q: p.label }); });
      }
      Object.keys(M.plats || {}).filter(function (k) {
        var p = M.plats[k]; return [p.label].concat(p.syn || []).some(matches);
      }).some(function (k) {
        if (opts.length >= (dishOnly ? 8 : 10)) return true;
        var n = D.items.filter(function (it) { return T.dishMatches(it, k, M).length; }).length;
        if (n) add({ type: 'Plat · ' + n, label: M.plats[k].label,
          q: M.plats[k].label, href: dishOnly ? null : T.BASE + 'plats/?q=' + encodeURIComponent(M.plats[k].label) });
        return false;
      });
      if (t && opts.length < 8) {
        D.items.forEach(function (it) { (it.dishes || []).forEach(function (d) {
          if (opts.length < 8 && matches(d.name)) add({ type: 'À la carte', label: d.name, q: d.name,
            href: dishOnly ? null : T.BASE + 'plats/?q=' + encodeURIComponent(d.name) });
        }); });
      }
      opts = opts.slice(0,10);
      if (!opts.length) { close(); return; }
      list.innerHTML = opts.map(function (o, i) {
        return '<li role="option" id="' + list.id + '-' + i + '" aria-selected="false" data-i="' + i + '"><strong>' + T.esc(o.label) + '</strong><small>' + T.esc(o.type) + '</small></li>';
      }).join('') + (!t && opts.some(function (o) { return o.type === 'Récent'; }) ? '<li class="sg-clear" role="option" id="' + list.id + '-x" data-clear="1"><small>Effacer l’historique</small></li>' : '');
      list.hidden = false; input.setAttribute('aria-expanded', 'true'); active = -1;
    }
    function move(d) {
      var n = list.querySelectorAll('[role=option]').length;
      if (!n) return;
      active = (active + d + n) % n;
      Array.prototype.forEach.call(list.querySelectorAll('[role=option]'), function (li, i) { li.setAttribute('aria-selected', i === active ? 'true' : 'false'); });
      var cur = list.querySelectorAll('[role=option]')[active];
      input.setAttribute('aria-activedescendant', cur.id);
    }
    function pick(li) {
      if (li.hasAttribute('data-clear')) { T.store.set('history', []); close(); input.focus(); return; }
      var o = opts[+li.getAttribute('data-i')];
      close();
      if (o.href) { location.href = o.href; return; }
      input.value = o.q; onPick(o.q);
    }
    input.addEventListener('input', render);
    input.addEventListener('focus', render);
    input.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); if (list.hidden) render(); move(1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); move(-1); }
      else if (e.key === 'Escape') close();
      else if (e.key === 'Enter' && active >= 0 && !list.hidden) { e.preventDefault(); pick(list.querySelectorAll('[role=option]')[active]); }
    });
    list.addEventListener('mousedown', function (e) { e.preventDefault(); });
    list.addEventListener('click', function (e) { var li = e.target.closest('[role=option]'); if (li) pick(li); });
    input.addEventListener('blur', function () { setTimeout(close, 100); });
  }

  /* ---------- formulaire de l'accueil et des en-têtes ---------- */
  function initForms(D, idx) {
    Array.prototype.forEach.call(document.querySelectorAll('form[data-usearch]'), function (form) {
      var input = form.querySelector('input[name=q]'), list = form.querySelector('[role=listbox]');
      if (!input || !list) return;
      combobox(input, list, D, idx, function (q) { remember(q); if (form.requestSubmit) form.requestSubmit(); else form.submit(); }, form.getAttribute('data-suggest') === 'dish');
      form.addEventListener('submit', function () { remember(input.value.trim()); });
    });
  }

  /* ---------- page de résultats /recherche/ ---------- */
  var SORTS = {
    pertinence: null,
    distance: function (a, b, c) { return T.km(c, a) - T.km(c, b); },
    nom: function (a, b) { return a.name.localeCompare(b.name, 'fr'); },
    prix: function (a, b) { var pa = a._price, pb = b._price; return (pa ? pa.lo : 999) - (pb ? pb.lo : 999) || a.name.localeCompare(b.name, 'fr'); },
    fraicheur: function (a, b) { return (b.verifie || b.menuDate || '').localeCompare(a.verifie || a.menuDate || '') || a.name.localeCompare(b.name, 'fr'); },
    halal: function (a, b) { return T.LEVEL_RANK(a.halal) - T.LEVEL_RANK(b.halal) || a.name.localeCompare(b.name, 'fr'); }
  };
  function initResults(D, idx) {
    var form = document.getElementById('rsearch'), box = document.getElementById('rResults'), chips = document.getElementById('rChips');
    var whenSel = document.getElementById('rWhen'), whenAt = document.getElementById('rWhenAt'), sortSel = document.getElementById('rSort'), radiusSel = document.getElementById('rRadius');
    var params = new URLSearchParams(location.search);
    var ignored = (params.get('sans') || '').split(',').filter(Boolean);
    var shown = 20, ctx = { radius: parseFloat(params.get('rayon')) || 1.5 };
    form.q.value = params.get('q') || '';
    if (params.get('pres') === '1' && !/autour de moi/.test(norm(form.q.value))) form.q.value = (form.q.value + ' autour de moi').trim();
    if (params.get('quand')) { whenSel.value = 'at'; whenAt.value = params.get('quand'); whenAt.hidden = false; }
    if (params.get('tri') && SORTS.hasOwnProperty(params.get('tri'))) sortSel.value = params.get('tri');
    radiusSel.value = String(ctx.radius);
    whenSel.addEventListener('change', function () { whenAt.hidden = whenSel.value !== 'at'; if (whenSel.value !== 'at' || whenAt.value) go(); });
    whenAt.addEventListener('change', go);
    sortSel.addEventListener('change', function () { update(); render(); });
    radiusSel.addEventListener('change', function () { ctx.radius = parseFloat(radiusSel.value); update(); run(); });
    form.addEventListener('submit', function (e) { e.preventDefault(); ignored = []; remember(form.q.value.trim()); go(); });
    chips.addEventListener('click', function (e) {
      var b = e.target.closest('[data-drop]'); if (!b) return;
      ignored.push(b.getAttribute('data-drop')); update(); run();
    });
    box.addEventListener('click', function (e) {
      if (e.target.closest('[data-more]')) { shown += 20; render(); }
      var d = e.target.closest('[data-drop]'); if (d) { ignored.push(d.getAttribute('data-drop')); update(); run(); }
    });
    function update() {
      var p = new URLSearchParams();
      if (form.q.value.trim()) p.set('q', form.q.value.trim());
      if (ignored.length) p.set('sans', ignored.join(','));
      if (whenSel.value === 'at' && whenAt.value) p.set('quand', whenAt.value);
      if (sortSel.value !== 'pertinence') p.set('tri', sortSel.value);
      if (ctx.radius !== 1.5) p.set('rayon', ctx.radius);
      window.history.replaceState(null, '', '?' + p.toString());
      document.getElementById('rShare').setAttribute('data-url', location.href);
    }
    function go() { shown = 20; update(); run(); }
    var last = null;
    function run() {
      var text = form.q.value.trim();
      var nowP = window.TayyibHours.parisNow();
      var q = parse(text, idx, D.meta, nowP);
      if (whenSel.value === 'now') q.when = { now: true, label: 'ouvert maintenant' };
      else if (whenSel.value === 'at' && whenAt.value) {
        var dtm = new Date(whenAt.value);
        if (!isNaN(dtm)) { var pn = window.TayyibHours.parisNow(dtm); q.when = { day: pn.day, min: pn.min, label: 'le ' + dtm.toLocaleString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }) }; }
      }
      var pre = Promise.resolve();
      ctx.center = null; ctx.centerLabel = '';
      if (q.near && ignored.indexOf('near') === -1) pre = T.locate().then(function (h) { ctx.center = h; }, function () { ctx.geoError = 'Position indisponible : autorisez la localisation, ou écrivez un lieu (« près de Gare de Lyon »).'; });
      else if (q.around && ignored.indexOf('around') === -1) {
        box.innerHTML = '<p class="hint" role="status">Recherche du lieu « ' + T.esc(q.around) + ' »…</p>';
        pre = geocode(q.around).then(function (g) { ctx.center = g; ctx.centerLabel = g.label; }, function () { ctx.geoError = 'Lieu « ' + q.around + ' » introuvable dans Paris et la petite couronne. Précisez-le (adresse, gare, quartier) ou choisissez une ville.'; });
      }
      ctx.geoError = null;
      pre.then(function () {
        var crit = criteria(q, D, ctx).filter(function (c) { return ignored.indexOf(c.key) === -1; });
        // Position refusée ou lieu introuvable : le critère reste actif et ne laisse rien passer (aucun élargissement),
        // la personne peut le retirer explicitement
        if (ctx.geoError) crit.push({ key: q.near ? 'near' : 'around', label: q.near ? 'Autour de moi (position indisponible)' : 'Autour de « ' + q.around + ' » (lieu introuvable)', test: function () { return false; } });
        var res = D.items.filter(function (it) { return crit.every(function (c) { return c.test(it); }); });
        last = { q: q, crit: crit, res: res, text: text };
        T.track('recherche');
        render();
      });
    }
    function render() {
      if (!last) return;
      var q = last.q, crit = last.crit, res = last.res.slice(), M = D.meta;
      chips.innerHTML = crit.filter(function (c) { return !c.hidden; }).map(function (c) {
        return '<li><span>' + T.esc(c.label) + '</span><button type="button" class="x" data-drop="' + c.key + '" aria-label="Retirer le critère ' + T.esc(c.label) + '">×</button></li>';
      }).join('') + (ignored.length ? '<li class="ign"><small>Critères retirés : ' + ignored.length + '</small></li>' : '');
      var sorter = SORTS[sortSel.value];
      if (sortSel.value === 'distance' && !(ctx.center || T.here())) sorter = SORTS.nom;
      if (sorter) res.sort(function (a, b) { return sorter(a, b, ctx.center || T.here()); });
      else res.sort(function (a, b) { return (ctx.center ? T.km(ctx.center, a) - T.km(ctx.center, b) : 0) || a.name.localeCompare(b.name, 'fr'); });
      var html = '';
      if (ctx.geoError) html += '<p class="notice" role="alert">' + T.esc(ctx.geoError) + '</p>';
      if (!last.text && !crit.filter(function (c) { return !c.hidden; }).length) {
        res = D.items.slice().sort(function(a,b) { return T.LEVEL_RANK(a.halal) - T.LEVEL_RANK(b.halal) || a.name.localeCompare(b.name, 'fr'); });
      }
      html += '<h2 class="h-sub" role="status">' + (res.length ? res.length + (res.length > 1 ? ' adresses' : ' adresse') : 'Aucune adresse') + ' pour votre recherche</h2>';
      if (q.when) {
        var unknown = res.length ? 0 : D.items.filter(function (it) { return !it._week; }).length;
        html += '<p class="hint">Horaires issus d’OpenStreetMap : ils peuvent être incomplets ou dépassés. ' + (unknown ? unknown + ' adresses n’ont pas d’horaires et ne peuvent pas apparaître ici.' : '') + '</p>';
      }
      if (!res.length) {
        html += '<div class="empty"><p><strong>Rien ne correspond à tous ces critères.</strong> Essayez une autre recherche ou retirez un filtre.</p><p class="chips">' +
          crit.filter(function (c) { return !c.hidden; }).map(function (c) { return '<button type="button" class="chip" data-drop="' + c.key + '">Sans « ' + T.esc(c.label) + ' »</button>'; }).join('') + '</p></div>';
      } else {
        html += '<ul class="cards">' + res.slice(0, shown).map(function (it) {
          var why = crit.map(function (c) { return c.why ? c.why(it) : null; }).filter(Boolean);
          return T.resultCard(it, M, { extra: why.length ? '<ul class="why-mini">' + why.map(function (w) { return '<li>' + T.esc(w) + '</li>'; }).join('') + '</ul>' : '' });
        }).join('') + '</ul>' + (res.length > shown ? '<p><button type="button" class="btn" data-more>Afficher 20 de plus</button></p>' : '');
      }
      // Plat cherché : les cuisines associées sont proposées à part, sans être comptées comme des résultats
      if (q.dishes) {
        var cus = [];
        q.dishes.forEach(function (d) { (M.plats[d].cuisines || []).forEach(function (c) { if (M.cuisinePages[c] && cus.indexOf(c) === -1) cus.push(c); }); });
        if (cus.length) html += '<section class="p-sec"><h2>Cuisines associées, susceptibles de correspondre</h2><p class="hint">Ces pages listent des restaurants de la cuisine : le plat n’y est pas confirmé.</p><p class="chips">' +
          cus.map(function (c) { return '<a class="chip" href="' + T.esc(T.BASE + 'halal/' + c + '/') + '">' + T.esc(M.cuisinePages[c]) + '</a>'; }).join('') + '</p></section>';
      }
      box.innerHTML = html;
      T.syncButtons();
    }
    document.getElementById('rShare').addEventListener('click', function () { T.share(location.href, 'Recherche Tayyib : ' + (form.q.value || 'restaurants halal')); });
    update(); run();
  }

  /* ---------- démarrage ---------- */
  if (HAS_DOM && T) {
    var forms = document.querySelectorAll('form[data-usearch]'), results = document.getElementById('rsearch');
    if (forms.length || results) {
      T.loadAll().then(function (D) {
        var idx = buildIndex(D.items, D.meta);
        initForms(D, idx);
        if (results) initResults(D, idx);
      }).catch(function (err) {
        if (window.console) console.error('Tayyib recherche :', err);
        var box = document.getElementById('rResults');
        if (box) box.innerHTML = '<p class="empty" role="alert">Impossible de charger la liste. Vérifiez votre connexion, puis <button type="button" class="lnk" onclick="location.reload()">réessayez</button>.</p>';
      });
    }
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { parse: parse, buildIndex: buildIndex, norm: norm, setT: function (t) { T = t; } };
})();
