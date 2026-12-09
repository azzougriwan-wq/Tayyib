// node tests/test_halal.js — règles halal (www/halal.js) sur les cas communs
const assert = require('assert');
const H = require('../www/halal.js');
const R = require('../data/halal-rules.json');
const C = require('./halal_cases.json');
for (const c of C.cases) {
  const r = H.effective(c.item, C.today, R);
  assert.deepStrictEqual({ level: r.level, expired: r.expired, expiresOn: r.expiresOn, missing: r.missing },
    { level: c.level, expired: c.expired, expiresOn: c.expiresOn, missing: c.missing }, c.name);
}
for (const c of C.allHalal) assert.strictEqual(H.allHalal(c.item, C.today, R), c.expect, JSON.stringify(c.item));
for (const c of C.alcohol) assert.deepStrictEqual(H.alcohol(c.item), c.expect, JSON.stringify(c.item));
assert.strictEqual(H.current({ halal: 'certification', halalExpires: '2027-02-09' }, C.today), 'non_verifie');
assert.strictEqual(H.current({ halal: 'certification', halalExpires: '2027-02-10' }, C.today), 'certification');
assert.strictEqual(H.current({}, C.today), 'non_verifie');
assert.deepStrictEqual(H.VERIFIED_KEYS, R.levels.filter(l => l.verified).map(l => l.key));
console.log('halal.js : ' + C.cases.length + ' cas de statut, tout halal et alcool OK');
