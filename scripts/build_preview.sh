#!/usr/bin/env bash
# Build isolé du vrai site, avec l'instantané versionné, sans donnée de recette fictive.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
OUT="${1:-dist-test/Tayyib}"
export SITE_URL="${SITE_URL:-http://127.0.0.1:8799/Tayyib/}"
export MINIFY=1
export TAYYIB_PHOTOS=1
bash scripts/build_web.sh "$OUT"
python3 scripts/build_seo.py --dist "$OUT" --site "$SITE_URL" --no-geocode --admin-out ""
python3 scripts/check_site.py "$OUT" --recette
python3 - "$OUT" <<'PY'
import json, pathlib, re, sys
root = pathlib.Path(sys.argv[1])
# Empêcher l'indexation de la préversion, après contrôle du sitemap de génération.
for p in root.rglob("*.html"):
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'<meta\s+name=["\']robots["\'][^>]*>', '', s, flags=re.I)
    s = s.replace('</head>', '<meta name="robots" content="noindex,nofollow,noarchive">\n</head>', 1)
    p.write_text(s, encoding="utf-8")
(root/"robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
(root/"sitemap.xml").unlink(missing_ok=True)
data = json.loads((root/"data/restaurants.json").read_text())
sys.path.insert(0, "scripts")
import halal_rules
original = json.loads(pathlib.Path("www/data/restaurants.json").read_text())["items"]
expected = {it["id"] for it in original if halal_rules.effective(it)["level"] not in ("partiel", "contradictoire")}
assert {it["id"] for it in data["items"]} == expected
assert all(it["halal"] not in ("partiel", "contradictoire") for it in data["items"])
print("Photos locales :", len(list((root / "photos").glob("*.jpg"))))
assert all(not x["id"].startswith("e2e-") for x in data["items"])
print("Préversion web : %d fiches réelles, sans indexation." % len(data["items"]))
PY
