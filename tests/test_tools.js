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
const ver = { prixMoyen: { v: 25, date: '2026-12-01' } }; ver._price = T.priceOf(ver);
const menu = { dishes: [{ name: 'Couscous royal', price: 18 }, { name: 'Thé', price: 3 }], menuDate: '2026-12-01' }; menu._price = T.priceOf(menu);
assert.strictEqual(T.budgetFit(est, 0, 10), 'est');
assert.strictEqual(T.budgetFit(est, 20, 30), null);
assert.strictEqual(T.budgetFit(ver, 20, 30), 'ver');
assert.strictEqual(T.budgetFit(ver, 0, 10), null);
assert.strictEqual(T.budgetFit(menu, 15, 20), 'ver');
assert.strictEqual(T.budgetFit({ _price: null }, 0, 10), null);
console.log('tools.js : recherche par plat et budget OK');
