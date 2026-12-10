// node tests/test_search.js — analyse des requêtes de la recherche universelle (www/search.js)
const assert = require('assert');
const T = require('../www/tools.js'), S = require('../www/search.js'); S.setT(T);
const P = require('../data/plats.json');
const meta = { plats: P.plats, stop: P.stop,
  cuisines: { marocaine: 'Marocaine', japonaise: 'Japonaise', burger: 'Burger' },
  cuisineFamily: { marocaine: 'monde', japonaise: 'monde', burger: 'classique' },
  cuisineSyn: { marocaine: ['marocain', 'maroc', 'tajine'] },
  kinds: { boucherie: 'Boucherie', boulangerie: 'Boulangerie', traiteur: 'Traiteur' } };
const idx = S.buildIndex([{ loc: 'Paris 19e' }, { loc: 'Montreuil' }, { loc: 'Saint-Denis' }, { loc: 'Paris 1er' }], meta);
const now = { day: 2, min: 600 };
const p = q => S.parse(q, idx, meta, now);

let r = p('Couscous à Paris 19');
assert.deepStrictEqual(r.dishes, ['couscous']); assert.strictEqual(r.place.label, 'Paris 19e'); assert.ok(!r.cuisine);
r = p('Tajine à Montreuil');   // « tajine » est un plat, jamais assimilé à la cuisine marocaine
assert.deepStrictEqual(r.dishes, ['tajine']); assert.strictEqual(r.place.label, 'Montreuil'); assert.ok(!r.cuisine);
r = p('Burger halal moins de 15 euros');
assert.deepStrictEqual(r.dishes, ['burger']); assert.deepStrictEqual(r.budget, { lo: 0, hi: 15 });
r = p('Restaurant familial sans alcool');
assert.ok(r.attrs.family && r.attrs.noalc); assert.ok(!r.name);
r = p('Japonais halal ouvert ce soir');
assert.strictEqual(r.cuisine, 'japonaise'); assert.strictEqual(r.when.min, 20 * 60); assert.strictEqual(r.when.day, 2);
r = p('Boucherie halal à Saint-Denis');
assert.strictEqual(r.kind, 'boucherie'); assert.strictEqual(r.place.label, 'Saint-Denis');
r = p('Restaurant marocain pour six personnes');
assert.strictEqual(r.cuisine, 'marocaine'); assert.strictEqual(r.people, 6);
r = p('pizza près de gare de lyon');
assert.deepStrictEqual(r.dishes, ['pizza']); assert.strictEqual(r.around, 'gare de lyon');
r = p('dimanche midi 75001');
assert.strictEqual(r.when.day, 6); assert.strictEqual(r.place.label, 'Paris 1er');
r = p('kebeb');  // faute de frappe
assert.deepStrictEqual(r.dishes, ['kebab']);
console.log('search.js : analyse des requêtes OK');
