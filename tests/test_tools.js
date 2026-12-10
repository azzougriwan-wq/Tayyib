// node tests/test_tools.js — recherche par plat et budget (www/tools.js)
const T = require('../www/tools.js');
const M = require('../data/plats.json');
const assert = require('assert');

const first = q => (T.findDishes(q, M)[0] || {}).key;
// Formulations naturelles, fautes de frappe, synonymes
assert.strictEqual(first('je veux manger un bon couscous'), 'couscous');
assert.strictEqual(first('raamen'), 'ramen');
assert.strictEqual(first('tartiflete'), 'tartiflette');
assert.strictEqual(first('bœuf bourguignon'), 'bourguignon');
assert.strictEqual(first('korean bbq'), 'bbq-coreen');
assert.strictEqual(first('chawarma'), 'shawarma');
assert.strictEqual(first('fondue savoyarde'), 'fondue');
assert.strictEqual(first('kebeb'), 'kebab');
assert.deepStrictEqual(T.findDishes('halal paris', M), []);

// Budget : un prix vérifié compte dans sa tranche ; une fourchette estimée est « à confirmer »
const est = { price: 'lt15' }; est._price = T.priceOf(est);
const ver = { prixMoyen: { v: 25, date: '2026-12-01', by: 'tayyib' } }; ver._price = T.priceOf(ver);
// Prix moyen sans date ou sans source : jamais présenté comme vérifié, ignoré
assert.strictEqual(T.priceOf({ prixMoyen: 25 }), null);
assert.strictEqual(T.priceOf({ prixMoyen: { v: 25, date: '2026-12-01' } }), null);
assert.strictEqual(T.priceOf({ prixMoyen: { v: 25, src: 'https://exemple.fr' }, price: 'lt15' }).kind, 'estime');
const menu = { dishes: [{ name: 'Couscous royal', price: 18 }, { name: 'Thé', price: 3 }], menuDate: '2026-12-01', menuBy: 'tayyib' }; menu._price = T.priceOf(menu);
// Carte sans source, ou prix moyen « communautaire » sans lien : jamais présentés comme vérifiés
assert.strictEqual(T.priceOf({ dishes: [{ name: 'Couscous', price: 18 }], menuDate: '2026-12-01' }), null);
assert.strictEqual(T.priceOf({ prixMoyen: { v: 20, date: '2026-12-01', by: 'communaute' } }), null);
assert.strictEqual(T.priceOf({ prixMoyen: { v: 20, date: '2026-12-01', by: 'communaute', src: 'https://exemple.fr/avis' } }).kind, 'moyen');
assert.strictEqual(T.budgetFit(est, 0, 10), 'estime');
assert.strictEqual(T.budgetFit(est, 20, 30), null);
assert.strictEqual(T.budgetFit(ver, 20, 30), 'moyen');
assert.strictEqual(T.budgetFit(ver, 0, 10), null);
// Un plat dans la tranche ne fait pas un repas dans la tranche
assert.strictEqual(T.budgetFit(menu, 0, 10), 'plat');
assert.strictEqual(T.budgetFit(menu, 15, 20), 'plat');
const formule = { offers: [{ type: 'menu', title: 'Formule midi', price: 14, from: '2000-01-01', to: '2999-12-31' }], price: 'gt30' };
assert.strictEqual(T.budgetFit(formule, 10, 15), 'menu');
assert.strictEqual(T.budgetFit({}, 0, 10), null);
// Saisie du budget
assert.deepStrictEqual(T.parseBudget('', '12,50'), { lo: 0, hi: 12.5 });
assert.ok(T.parseBudget('-3', '10').error);
assert.ok(T.parseBudget('20', '10').error);
assert.ok(T.parseBudget('abc', '').error);
assert.ok(T.parseBudget('', '').error);
assert.strictEqual(T.parseGuests('4'), 4);
assert.strictEqual(T.parseGuests('0'), null);
assert.strictEqual(T.parseGuests('2.5'), null);
console.log('tools.js : recherche par plat et budget OK');
// Import de favoris : format validé, identifiants inconnus ignorés
const byId = { a1: {}, b2: {} };
assert.ok(T.validateImport({ app: 'autre' }, byId).error);
assert.ok(T.validateImport({ app: 'tayyib', version: 1, favs: 'x' }, byId).error);
const v = T.validateImport({ app: 'tayyib', version: 1, favs: ['a1', 'zz', '<script>'], collections: [{ name: '  En   famille ', ids: ['b2', 'nope'] }, { name: '', ids: [] }] }, byId);
assert.deepStrictEqual(v.favs, ['a1']); assert.strictEqual(v.skipped, 2);
assert.deepStrictEqual(v.collections, [{ name: 'En famille', ids: ['b2'] }]);
console.log('tools.js : import des favoris OK');
