#!/usr/bin/env bash
# Site de recette pour les tests de bout en bout (jamais publié).
#   bash tests/e2e/build.sh /tmp/e2e
# VENDOR_DIR=<dossier avec leaflet.js…> évite le téléchargement des bibliothèques de carte (poste hors ligne).
set -euo pipefail
export TAYYIB_INTERNAL_TEST=1
OUT="${1:-/tmp/tayyib-e2e}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
if [ -n "${VENDOR_DIR:-}" ]; then
  SKIP_VENDOR=1 bash "$ROOT/scripts/build_web.sh" "$OUT" >/dev/null
  mkdir -p "$OUT/vendor" && cp "$VENDOR_DIR"/* "$OUT/vendor/"
else
  bash "$ROOT/scripts/build_web.sh" "$OUT" >/dev/null
fi
python3 "$ROOT/tests/e2e/fixture.py" "$OUT"
python3 "$ROOT/scripts/build_seo.py" --dist "$OUT" --site "http://127.0.0.1:8799/Tayyib/" --no-geocode --admin-out "$OUT.admin.html" | tail -1
python3 "$ROOT/scripts/check_site.py" "$OUT" --recette | tail -2

# Page de recette du consentement : publicité et statistiques « configurées » avec des identifiants factices.
# Les requêtes vers Google et GoatCounter sont interceptées par les tests : rien ne sort.
python3 - "$OUT" <<'EOF'
import sys, re, os
d = sys.argv[1]
s = open(os.path.join(d, "plats", "index.html"), encoding="utf-8").read()
cfg = ('<script id="consent-cfg" type="application/json">{"base": "/Tayyib/", "ads": "ca-pub-0000000000000000", "gc": "recette"}</script>\n'
       '<script src="/Tayyib/consent.js" defer></script>\n')
ad = ('<aside class="ad" aria-label="Publicité" hidden><span class="ad-label">Publicité</span>'
      '<ins class="adsbygoogle" style="display:block" data-ad-client="ca-pub-0000000000000000" data-ad-format="auto"></ins></aside>')
s = s.replace("</main>", ad + "</main>", 1)
s = s.replace('Confidentialité</a></p>', 'Confidentialité</a> · <button type="button" class="linkbtn" data-consent-open>Gérer les cookies</button></p>', 1)
s = s.replace("</body>", cfg + "</body>", 1)
s = re.sub(r'<link rel="canonical"[^>]*>', '', s)
os.makedirs(os.path.join(d, "recette-consentement"), exist_ok=True)
open(os.path.join(d, "recette-consentement", "index.html"), "w", encoding="utf-8").write(s)
print("Page de recette du consentement prête")
EOF
