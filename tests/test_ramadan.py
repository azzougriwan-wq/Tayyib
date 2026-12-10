"""Coucher du soleil à Paris (iftar indicatif) : comparé à une référence indépendante, passages d'heure compris.
Références : bibliothèque astral 3.2 (Paris 48,86 N 2,35 E), calculées le 2026-12-10. Tolérance 2 minutes."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import build_seo  # noqa: E402

REF = {"2027-02-08": "17:58", "2027-03-09": "18:45", "2026-06-21": "21:57", "2026-12-21": "16:55"}
for day, hm in REF.items():
    got = build_seo.sunset_paris(dt.date.fromisoformat(day))
    want = int(hm[:2]) * 60 + int(hm[3:])
    assert abs(got - want) <= 2, (day, got, want)
# Passage à l'heure d'été (2027-03-28) : le coucher « saute » d'environ une heure, sans dépasser minuit
a = build_seo.sunset_paris(dt.date(2027, 3, 27))
b = build_seo.sunset_paris(dt.date(2027, 3, 28))
assert 55 <= b - a <= 62 and b < 24 * 60, (a, b)
print("Ramadan : coucher du soleil conforme à la référence (±2 min), changement d'heure OK")
