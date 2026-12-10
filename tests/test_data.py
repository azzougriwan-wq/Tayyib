#!/usr/bin/env python3
"""python3 tests/test_data.py — statuts halal, offres, fiche famille, journal des changements, contrôle des données."""
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import changes  # noqa: E402
import check_data  # noqa: E402
import fetch_osm as F  # noqa: E402

today = dt.date(2027, 2, 10)
# Un statut vérifié expire après 12 mois, ou quand le certificat arrive à échéance
CERT = {"certBody": "O", "verifie": "2026-12-01", "src": "x", "passport": {"certRef": "r", "perimetre": "integral"}}
ok = F.effective_level(dict(CERT, halal="certification", passport=dict(CERT["passport"], certUntil="2027-06-30")), today)
assert ok["halal"] == "certification" and ok["halalExpires"] == "2027-06-30", ok
old = F.effective_level({"halal": "fournisseurs", "verifie": "2025-12-01", "src": "x", "passport": {"docs": ["f"]}}, today)
assert old["halal"] == "non_verifie" and old["halalExpired"] and old["halalDeclared"] == "fournisseurs", old
gone = F.effective_level(dict(CERT, halal="certification", passport=dict(CERT["passport"], certUntil={"v": "2027-01-31"})), today)
assert gone["halal"] == "non_verifie", gone
weak = F.effective_level({"halal": "fournisseurs", "verifie": "2026-12-01", "src": "x", "passport": {"supplier": "X"}}, today)
assert weak["halal"] == "non_verifie" and weak["halalMissing"] == ["docs"], weak
# Alcool : un comptoir ne dit rien de l'alcool
assert F.alcohol_of({"bar": "yes"}) is None and F.alcohol_of({"drink:wine": "yes"}) is True
assert F.effective_level({"halal": "inconnu"}, today)["halal"] == "non_verifie"
assert F.effective_level({"halal": "contradictoire"}, today)["halal"] == "contradictoire"
# Offres arrivées à échéance retirées
it = F.prune_offers({"offers": [{"title": "a", "to": "2027-02-01"}, {"title": "b", "to": "2027-03-09"}]}, today)
assert [o["title"] for o in it["offers"]] == ["b"]
assert "offers" not in F.prune_offers({"offers": [{"title": "a", "to": "2027-01-01"}]}, today)
# Fiche famille issue d'OpenStreetMap
fam = F.family_of({"highchair": "yes", "kids_area": "no", "wheelchair": "limited"})
assert fam["chaiseHaute"]["v"] is True and fam["jeux"]["v"] is False and fam["pmr"]["v"] == "partiel", fam
# Les compléments famille et passeport s'ajoutent champ par champ
items = F.apply_overrides([{"id": "n1", "name": "A", "family": {"chaiseHaute": {"v": True, "by": "osm"}}}],
                          {"edit": {"n1": {"family": {"menuEnfant": True}}}})
assert set(items[0]["family"]) == {"chaiseHaute", "menuEnfant"}, items
# Journal des changements
a = [{"id": "1", "name": "A", "halal": "non_verifie"}, {"id": "2", "name": "B", "halal": "declare"}]
b = [{"id": "1", "name": "A", "halal": "certification", "offers": [{"type": "iftar", "title": "Menu", "from": "2027-02-08"}]},
     {"id": "3", "name": "C", "halal": "non_verifie"}]
kinds = sorted(c["t"] for c in changes.diff(a, b, "2027-02-10"))
assert kinds == ["certification", "ferme", "nouveau", "offre"], kinds
# Les données du dépôt passent le contrôle
assert check_data.main() == 0
print("Données : statuts, offres, famille, journal et contrôle OK")
