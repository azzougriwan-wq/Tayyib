"""Garde-fous de scripts/fetch_osm.py : liste vide refusée, chute anormale refusée, passage quotidien sans réseau."""
import datetime as dt, json, os, subprocess, sys, tempfile, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FETCH = [sys.executable, os.path.join(ROOT, "scripts", "fetch_osm.py")]
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import fetch_osm  # noqa: E402

assert fetch_osm.check_volume(0, 100, 0.2) == "liste vide"
assert fetch_osm.check_volume(0, 0, 0.2) == "liste vide"
assert fetch_osm.check_volume(79, 100, 0.2).startswith("chute anormale")
assert fetch_osm.check_volume(80, 100, 0.2) is None
assert fetch_osm.check_volume(5, 0, 0.2) is None

tmp = tempfile.mkdtemp()
try:
    ov = os.path.join(tmp, "overrides.json")
    json.dump({}, open(ov, "w"))
    out = os.path.join(tmp, "restaurants.json")
    # 1. Overpass muet partout (fixture vide) et aucune liste précédente : rien n'est écrit, code d'erreur
    empty = os.path.join(tmp, "vide.json"); json.dump({}, open(empty, "w"))
    r = subprocess.run(FETCH + ["--fixture", empty, "--out", out, "--overrides", ov, "--min-per-dep", "1"], capture_output=True, text=True)
    assert r.returncode == 2 and not os.path.exists(out), (r.returncode, r.stderr[-300:])
    # 2. Liste précédente valide puis panne totale : les départements gardent leurs entrées, la liste reste identique
    r = subprocess.run(FETCH + ["--fixture", os.path.join(ROOT, "tests", "fixture_overpass.json"), "--out", out, "--overrides", ov, "--min-per-dep", "1"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]
    before = json.load(open(out))
    r = subprocess.run(FETCH + ["--fixture", empty, "--out", out, "--overrides", ov, "--min-per-dep", "1"], capture_output=True, text=True)
    after = json.load(open(out))
    assert r.returncode == 0 and len(after["items"]) == len(before["items"]) > 0, (r.returncode, len(after["items"]))
    # 3. Chute anormale (un seul lieu renvoyé alors que la liste en comptait davantage, seuil 0) : refus, fichier intact
    one = json.load(open(os.path.join(ROOT, "tests", "fixture_overpass.json")))
    first_dep = next(k for k, v in one.items() if v.get("elements"))
    small = {first_dep: {"elements": one[first_dep]["elements"][:1]}}
    sp = os.path.join(tmp, "petit.json"); json.dump(small, open(sp, "w"))
    mtime = os.path.getmtime(out)
    r = subprocess.run(FETCH + ["--fixture", sp, "--out", out, "--overrides", ov, "--min-per-dep", "1", "--max-drop", "0"], capture_output=True, text=True)
    assert r.returncode == 2 and os.path.getmtime(out) == mtime and json.load(open(out)) == before, r.returncode
    # 4. Passage quotidien : aucune requête réseau, échéance appliquée
    data = json.load(open(out))
    it = data["items"][0]
    it.update({"halal": "fournisseurs", "docs": "factures", "verifie": "2000-01-01", "src": "factures consultées"})
    json.dump(data, open(out, "w"))
    r = subprocess.run(FETCH + ["--refresh", "--out", out, "--overrides", ov], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]
    got = next(x for x in json.load(open(out))["items"] if x["id"] == it["id"])
    assert got["halal"] == "non_verifie" and got.get("halalDeclared") == "fournisseurs" and got.get("halalExpired"), got
    # 5. Le passage suivant ne perd pas le statut saisi
    r = subprocess.run(FETCH + ["--refresh", "--out", out, "--overrides", ov], capture_output=True, text=True)
    got = next(x for x in json.load(open(out))["items"] if x["id"] == it["id"])
    assert got.get("halalDeclared") == "fournisseurs", got
    # 6. CA-01 : une correction d'overrides l'emporte sur un statut rétrogradé auparavant
    raw = os.path.join(tmp, "brut.json")
    r = subprocess.run(FETCH + ["--fixture", os.path.join(ROOT, "tests", "fixture_overpass.json"), "--out", out, "--overrides", ov,
                                "--min-per-dep", "1", "--raw", raw], capture_output=True, text=True)
    assert r.returncode == 0 and os.path.exists(raw), r.stderr[-300:]
    rid = json.load(open(raw))["items"][0]["id"]
    json.dump({"edit": {rid: {"halal": "certification", "certBody": "Org", "verifie": "2000-01-01", "src": "certificat",
                               "passport": {"certRef": "R1", "perimetre": "integral"}, "_note": "interne"}}}, open(ov, "w"))
    r = subprocess.run(FETCH + ["--refresh", "--out", out, "--overrides", ov, "--raw", raw], capture_output=True, text=True)
    got = next(x for x in json.load(open(out))["items"] if x["id"] == rid)
    assert got["halal"] == "non_verifie" and got["halalDeclared"] == "certification" and "_note" not in got, got
    json.dump({"edit": {rid: {"halal": "fournisseurs", "docs": ["factures"], "verifie": dt.date.today().isoformat(), "src": "factures vues"}}}, open(ov, "w"))
    r = subprocess.run(FETCH + ["--refresh", "--out", out, "--overrides", ov, "--raw", raw], capture_output=True, text=True)
    got = next(x for x in json.load(open(out))["items"] if x["id"] == rid)
    assert got["halal"] == "fournisseurs" and not got.get("halalDeclared"), got
    # 7. CA-02 : une correction supprimée est annulée dès le passage léger suivant (base = instantané brut)
    json.dump({}, open(ov, "w"))
    r = subprocess.run(FETCH + ["--refresh", "--out", out, "--overrides", ov, "--raw", raw], capture_output=True, text=True)
    got = next(x for x in json.load(open(out))["items"] if x["id"] == rid)
    assert got["halal"] != "fournisseurs" and "src" not in got or got.get("src") != "factures vues", got
    # 8. Recensement : la date documentaire reste stable à travers les passages,
    # ne devient pas la date du robot et disparaît si la correction est retirée.
    old_date = "2024-06-15"
    json.dump({"edit": {rid: {"halal": "declare", "src": "https://example.org/restaurant",
                               "recensementDate": old_date, "recensementNote": "Déclaration de recette"}}}, open(ov, "w"))
    r = subprocess.run(FETCH + ["--refresh", "--out", out, "--overrides", ov, "--raw", raw], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]
    first = json.load(open(out))
    assert first.get("editorialUpdated") == old_date, first.get("editorialUpdated")
    r = subprocess.run(FETCH + ["--refresh", "--out", out, "--overrides", ov, "--raw", raw], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]
    second = json.load(open(out))
    assert second.get("editorialUpdated") == old_date and second["updated"] == first["updated"], second.get("editorialUpdated")
    json.dump({}, open(ov, "w"))
    r = subprocess.run(FETCH + ["--refresh", "--out", out, "--overrides", ov, "--raw", raw], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]
    assert "editorialUpdated" not in json.load(open(out))
finally:
    shutil.rmtree(tmp)
print("fetch_osm : liste vide refusée, panne Overpass sans perte, chute anormale bloquée, passage quotidien OK")
