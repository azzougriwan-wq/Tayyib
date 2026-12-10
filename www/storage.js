/* Stockage local de Tayyib (favoris, collections, préférences…), partagé par la carte et le site.
   - Indisponible (navigation privée stricte, quota, refus) : mode temporaire en mémoire, signalé tel quel.
   - Valeur corrompue : effacée et signalée, la valeur par défaut est utilisée.
   - Mode « sans enregistrement » choisi dans Réglages : rien n'est écrit, sauf ce choix lui-même.
   set() renvoie true seulement si la valeur est réellement enregistrée sur l'appareil. */
(function (root) {
  'use strict';
  var PREFIX = 'tayyib.', mem = {}, listeners = [];
  var state = { available: false, noStore: false, corrupted: [] };

  function ls() { try { return root.localStorage || null; } catch (e) { return null; } }
  (function probe() {
    var s = ls();
    if (!s) return;
    try { s.setItem(PREFIX + '__t', '1'); s.removeItem(PREFIX + '__t'); state.available = true; } catch (e) { state.available = false; }
    if (state.available) { try { state.noStore = s.getItem(PREFIX + 'nostore') === '1'; } catch (e) { /* ignoré */ } }
  })();

  function persistent() { return state.available && !state.noStore; }
  function get(k, d) {
    if (Object.prototype.hasOwnProperty.call(mem, k)) return mem[k];
    if (!persistent()) return d;
    var raw;
    try { raw = ls().getItem(PREFIX + k); } catch (e) { return d; }
    if (raw == null) return d;
    var v, ok = true;
    try { v = JSON.parse(raw); } catch (e) { ok = false; }
    // Valeur lisible mais du mauvais type (ex. {} au lieu d'une liste) : traitée comme illisible
    if (ok && d != null && kind(v) !== kind(d)) ok = false;
    if (!ok) {
      try { ls().removeItem(PREFIX + k); } catch (e2) { /* ignoré */ }
      if (state.corrupted.indexOf(k) === -1) state.corrupted.push(k);
      notify('corrupted', k);
      return d;
    }
    return v;
  }
  function kind(x) { return x === null ? 'null' : Array.isArray(x) ? 'array' : typeof x; }
  function set(k, v) {
    if (!persistent()) { mem[k] = v; notify('memory', k); return false; }
    try { ls().setItem(PREFIX + k, JSON.stringify(v)); delete mem[k]; return true; } catch (e) {
      mem[k] = v;
      // Valeur trop grosse (quota) : seule cette clé passe en mémoire ; stockage réellement refusé : tout passe en mémoire
      var still = false;
      try { ls().setItem(PREFIX + '__t', '1'); ls().removeItem(PREFIX + '__t'); still = true; } catch (e2) { /* refusé */ }
      if (!still) state.available = false;
      notify(still ? 'quota' : 'memory', k);
      return false;
    }
  }
  function del(k) { delete mem[k]; if (state.available) { try { ls().removeItem(PREFIX + k); } catch (e) { /* ignoré */ } } }
  var KEYS = ['favs', 'collections', 'compare', 'alerts', 'history', 'prefs', 'theme', 'consent', 'nocount', 'lang', 'view', 'remoteData', 'hideInstall', 'hideDonate'];
  function wipe() { KEYS.forEach(del); }
  /* Mode sans enregistrement : efface tout, puis n'écrit plus rien (seul ce choix est retenu) */
  function setNoStore(on) {
    if (on) { wipe(); }
    state.noStore = !!on;
    if (state.available) { try { if (on) ls().setItem(PREFIX + 'nostore', '1'); else ls().removeItem(PREFIX + 'nostore'); } catch (e) { /* ignoré */ } }
    notify('mode');
  }
  function on(fn) { listeners.push(fn); }
  function notify(type, k) { listeners.forEach(function (fn) { try { fn(type, k); } catch (e) { /* ignoré */ } }); }
  function status() { return { persistent: persistent(), available: state.available, noStore: state.noStore, corrupted: state.corrupted.slice() }; }

  var api = { get: get, set: set, del: del, wipe: wipe, setNoStore: setNoStore, status: status, on: on, KEYS: KEYS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TayyibStore = api;
})(typeof window !== 'undefined' ? window : this);
