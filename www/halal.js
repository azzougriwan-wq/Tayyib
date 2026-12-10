/* Règles halal de Tayyib, partagées par la carte, les outils et les tests.
   Les règles elles-mêmes (statuts, durée de validité, pièces exigées) sont dans data/halal-rules.json ;
   scripts/halal_rules.py applique exactement la même logique au moment de la génération.
   Utilisation : TayyibHalal.effective(item, 'AAAA-MM-JJ', rules) → { level, expired, expiresOn, missing } */
(function (root) {
  'use strict';

  /* Dans le navigateur, les fiches arrivent déjà évaluées (restaurants.json) : ces deux clés suffisent.
     tests/test_halal.js vérifie qu'elles correspondent à data/halal-rules.json. */
  var VERIFIED_KEYS = ['certification', 'fournisseurs'];
  function val(x) { return x && typeof x === 'object' && !Array.isArray(x) ? x.v : x; }
  function by(x) { return x && typeof x === 'object' && !Array.isArray(x) ? x.by : undefined; }
  function isDate(s) {
    if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
    var d = new Date(s + 'T00:00:00Z');
    return !isNaN(d) && d.toISOString().slice(0, 10) === s; // date réelle : pas de 30 février (même règle qu'en Python)
  }
  function addDays(iso, n) {
    var d = new Date(iso + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  }
  /* Un champ se lit dans le passeport, sinon sur la fiche (certBody, verifie, src y figurent souvent) */
  function field(it, key) {
    var pp = it.passport || {};
    var v = Object.prototype.hasOwnProperty.call(pp, key) ? val(pp[key]) : val(it[key]);
    if (Array.isArray(v)) return v.length ? v : null;
    return v === '' ? null : v;
  }
  function levelKeys(rules) { return rules.levels.map(function (l) { return l.key; }); }
  function isVerified(level, rules) {
    return rules.levels.some(function (l) { return l.key === level && l.verified; });
  }

  function effective(it, today, rules) {
    // Statut saisi : halalDeclared s'il a déjà été rétrogradé à une mise à jour précédente
    var src = it.halalDeclared || it.halal;
    var level = levelKeys(rules).indexOf(src) === -1 ? 'non_verifie' : src;
    var out = { level: level, declared: level, expired: false, expiresOn: null, missing: [] };
    if (!isVerified(level, rules)) return out;
    var req = rules.requirements[level] || {};
    Object.keys(req).forEach(function (k) {
      var v = field(it, k);
      if (v == null || (k === 'verifie' && !isDate(String(v)))) out.missing.push(k);
    });
    if (out.missing.length) { out.level = 'non_verifie'; return out; }
    // Échéance applicable la plus proche : 12 mois après la vérification, ou fin du certificat
    var exp = addDays(String(field(it, 'verifie')), rules.validityDays);
    var until = field(it, 'certUntil');
    if (level === 'certification' && until && isDate(String(until)) && String(until) < exp) exp = String(until);
    out.expiresOn = exp;
    if (today > exp) { out.level = 'non_verifie'; out.expired = true; }
    return out;
  }

  /* « Tout halal » : uniquement ce qui est vérifié ou déclaré avec sa source ; OpenStreetMap reste communautaire */
  function allHalal(it, today, rules) {
    var per = (it.passport || {}).perimetre;
    if (val(per) === 'integral') {
      var b = by(per) || 'restaurateur';
      var lvl = rules ? effective(it, today, rules).level : current(it, today);
      if (b === 'tayyib' && (rules ? isVerified(lvl, rules) : VERIFIED_KEYS.indexOf(lvl) !== -1)) return 'verifie';
      if (b === 'restaurateur' && (it.src || (per && per.src))) return 'declare';
      return 'communautaire';
    }
    return it.halalOnly ? 'communautaire' : null;
  }

  /* Alcool : uniquement une information explicite. 'confirme' = déclaré par le restaurateur ou vérifié */
  function alcohol(it) {
    var pa = (it.passport || {}).alcohol;
    if (pa != null && val(pa) != null) {
      var b = by(pa) || 'restaurateur';
      return { value: val(pa), nature: b === 'tayyib' ? 'verifie' : b === 'restaurateur' ? 'declare' : 'communautaire' };
    }
    if (typeof it.alcohol === 'boolean') return { value: it.alcohol, nature: 'communautaire' };
    return { value: null, nature: null };
  }

  /* Statut à afficher aujourd'hui pour une fiche déjà calculée à la génération (restaurants.json) :
     une vérification échue depuis est masquée tout de suite, sans attendre la mise à jour suivante. */
  function current(it, today) {
    if (it.halalExpires && today > it.halalExpires) return 'non_verifie';
    return it.halal || 'non_verifie';
  }
  function todayParis() {
    try {
      return new Intl.DateTimeFormat('fr-CA', { timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()).slice(0, 10);
    } catch (e) { return new Date().toISOString().slice(0, 10); }
  }

  var api = { VERIFIED_KEYS: VERIFIED_KEYS, current: current, todayParis: todayParis, effective: effective, allHalal: allHalal, alcohol: alcohol, isVerified: isVerified, field: field, val: val };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TayyibHalal = api;
})(typeof window !== 'undefined' ? window : this);
