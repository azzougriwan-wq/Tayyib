#!/usr/bin/env python3
"""python3 tests/test_halal.py — mêmes cas que tests/test_halal.js, pour scripts/halal_rules.py."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import halal_rules as H  # noqa: E402

C = json.load(open(os.path.join(ROOT, "tests", "halal_cases.json"), encoding="utf-8"))
for c in C["cases"]:
    r = H.effective(c["item"], C["today"])
    got = {k: r[k] for k in ("level", "expired", "expiresOn", "missing")}
    want = {k: c[k] for k in ("level", "expired", "expiresOn", "missing")}
    assert got == want, (c["name"], got, want)
for c in C["allHalal"]:
    assert H.all_halal(c["item"], C["today"]) == c["expect"], c
for c in C["alcohol"]:
    assert H.alcohol(c["item"]) == c["expect"], c
print("halal_rules.py : %d cas de statut, tout halal et alcool OK" % len(C["cases"]))
