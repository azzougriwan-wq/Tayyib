#!/usr/bin/env node
/* Lit les horaires OpenStreetMap de chaque restaurant avec www/hours.js (le même code que l'appli)
   et écrit pour chacun la semaine en minutes, lundi = 0. Utilisé par scripts/build_seo.py.
     node scripts/week.js www/data/restaurants.json > /tmp/weeks.json */
'use strict';
var fs = require('fs');
var path = require('path');
var H = require(path.join(__dirname, '..', 'www', 'hours.js'));

var data = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
var out = {};
(data.items || []).forEach(function (it) {
  if (!it.oh) return;
  try {
    var w = H.parse(it.oh);
    if (w) out[it.id] = w;
  } catch (e) { /* horaires illisibles : texte brut affiché */ }
});
process.stdout.write(JSON.stringify(out));
