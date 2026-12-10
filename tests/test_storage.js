// storage.js : succès réel, mode temporaire, quota plein (message exact), valeur illisible ou du mauvais type
const assert = require('assert');
function fakeLS(opts) {
  const m = {};
  return { getItem: k => (k in m ? m[k] : null), removeItem: k => { delete m[k]; },
    setItem: (k, v) => { if (opts.deny) throw new Error('refusé'); if (opts.quota && v.length > 50) { const e = new Error('quota'); e.name = 'QuotaExceededError'; throw e; } m[k] = String(v); }, _m: m };
}
function load(ls) {
  delete require.cache[require.resolve('../www/storage.js')];
  global.window = { localStorage: ls };
  return require('../www/storage.js');
}
let S = load(fakeLS({}));
assert.strictEqual(S.set('favs', ['a']), true);
assert.deepStrictEqual(S.get('favs', []), ['a']);
S = load(fakeLS({ deny: true }));
assert.strictEqual(S.status().persistent, false);
assert.strictEqual(S.set('favs', ['a']), false);
assert.ok(/n’enregistre rien/.test(S.why()));
assert.deepStrictEqual(S.get('favs', []), ['a']); // gardé en mémoire pour la visite
S = load(fakeLS({ quota: true }));
assert.strictEqual(S.set('remoteData', 'x'.repeat(100)), false);
assert.ok(/plein/.test(S.why()), S.why());
assert.strictEqual(S.status().persistent, true); // les petites valeurs s'enregistrent toujours
assert.strictEqual(S.set('favs', ['b']), true);
const ls = fakeLS({}); ls._m['tayyib.favs'] = '{}'; ls._m['tayyib.compare'] = '{pas du json';
S = load(ls);
assert.deepStrictEqual(S.get('favs', []), []);
assert.deepStrictEqual(S.get('compare', []), []);
assert.deepStrictEqual(S.status().corrupted.sort(), ['compare', 'favs']);
console.log('storage.js : succès réel, mode temporaire, stockage plein, valeurs illisibles OK');
