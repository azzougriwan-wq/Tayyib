#!/usr/bin/env python3
"""Contrôle du site généré avant publication (bloque la mise en ligne si une erreur est trouvée).

    python3 scripts/check_site.py dist

Erreurs :
- page interne publiée (admin/, rapport), mention « admin » dans robots.txt ;
- liste des restaurants vide ou illisible ;
- lien interne cassé (href/src vers une page ou un fichier du site absent) ;
- sitemap.xml : adresse hors du site, page absente, page « noindex » listée ;
- JSON-LD illisible ;
- lien javascript:, data: ou vbscript: ;
- secret probable (clé d'API, jeton GitHub, clé privée) ou clé Google Places renseignée (elle serait publique) ;
- appel à un service tiers (AdSense, GoatCounter) inscrit en dur dans une page au lieu de passer par consent.js ;
- mentions légales encore à compléter (champs entre crochets) : obligation légale, jamais remplie à la place du propriétaire.
  --recette lève ce seul blocage pour un site de test qui ne sera pas publié.
"""
import gzip
import html.parser
import json
import os
import re
import sys
import urllib.parse

SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
                    r"AIza[0-9A-Za-z_\-]{35}|xox[baprs]-[A-Za-z0-9-]{10,}|sk_live_[A-Za-z0-9]{20,})")
BAD_SCHEME = re.compile(r"^\s*(javascript|data|vbscript):", re.I)


class Links(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ld, self._ld, self.robots, self.scripts = [], [], None, "", []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ("href", "src"):
            if a.get(k) is not None:
                self.refs.append((tag, k, a[k]))
        if tag == "script":
            self.scripts.append(a.get("src") or "")
            if a.get("type") == "application/ld+json":
                self._ld = []
        if tag == "meta" and a.get("name") == "robots":
            self.robots = a.get("content") or ""

    def handle_data(self, data):
        if self._ld is not None:
            self._ld.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._ld is not None:
            self.ld.append("".join(self._ld))
            self._ld = None


def main(dist, recette=False):
    errors, warnings = [], []
    cfg = open(os.path.join(dist, "config.js"), encoding="utf-8").read() if os.path.exists(os.path.join(dist, "config.js")) else ""
    robots = open(os.path.join(dist, "robots.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(dist, "robots.txt")) else ""
    # Adresse publique : celle du sitemap déclaré dans robots.txt (écrit par build_seo.py)
    m = re.search(r"Sitemap:\s*(\S+)sitemap\.xml", robots)
    site = m.group(1) if m else ""
    if not site:
        errors.append("robots.txt sans ligne Sitemap")
    base = urllib.parse.urlparse(site).path or "/"

    # 1. Rien d'interne dans le site publié
    for bad in ("admin", "build", "rapport-admin"):
        if os.path.exists(os.path.join(dist, bad)):
            errors.append("dossier interne publié : %s/" % bad)
    if "admin" in robots:
        errors.append("robots.txt mentionne une page d'administration (elle ne doit plus exister)")
    if re.search(r"googlePlacesKey:\s*'[^']+'", cfg):
        errors.append("config.js : googlePlacesKey renseignée — une clé dans un site statique est publique ; ne pas l'activer")

    ml = os.path.join(dist, "mentions-legales.html")
    if os.path.exists(ml) and re.search(r'class="todo"|\[Nom et prénom', open(ml, encoding="utf-8").read()):
        (warnings if recette else errors).append("mentions-legales.html : informations de l'éditeur à compléter par le propriétaire")

    # 2. Données non vides
    try:
        data = json.load(open(os.path.join(dist, "data", "restaurants.json"), encoding="utf-8"))
        if not data.get("items"):
            errors.append("data/restaurants.json : liste vide")
    except Exception as ex:  # noqa: BLE001
        errors.append("data/restaurants.json illisible : %s" % ex)

    # 3. Pages : liens internes, JSON-LD, schémas d'URL, services tiers, secrets
    pages, noindex = {}, set()
    for root, _dirs, files in os.walk(dist):
        for f in files:
            p = os.path.join(root, f)
            rel = os.path.relpath(p, dist).replace(os.sep, "/")
            if f.endswith((".js", ".json", ".html", ".xml", ".txt", ".css")):
                try:
                    txt = open(p, encoding="utf-8").read()
                except UnicodeDecodeError:
                    continue
                if SECRET.search(txt) and not rel.startswith("vendor/"):
                    errors.append("%s : secret probable (%s…)" % (rel, SECRET.search(txt).group(0)[:8]))
            if not f.endswith(".html"):
                continue
            txt = open(p, encoding="utf-8").read()
            pr = Links()
            pr.feed(txt)
            pages[rel] = pr
            if "noindex" in pr.robots:
                noindex.add(rel)
            for raw in pr.ld:
                try:
                    json.loads(raw)
                except ValueError as ex:
                    errors.append("%s : JSON-LD illisible (%s)" % (rel, ex))
            if "images.pexels.com" in txt:
                errors.append("%s : photo chargée depuis Pexels (doit être copiée dans le site)" % rel)
            if "pagead2.googlesyndication.com" in txt or "gc.zgo.at" in txt:
                errors.append("%s : script publicitaire ou statistique inscrit en dur (doit passer par consent.js)" % rel)
            for tag, k, v in pr.refs:
                if BAD_SCHEME.match(v):
                    errors.append("%s : lien %s=%s refusé" % (rel, k, v[:40]))
                    continue
                u = urllib.parse.urlparse(v)
                if u.scheme or u.netloc or v.startswith(("#", "mailto:", "tel:")) or not v:
                    continue
                target = urllib.parse.unquote(u.path)
                if target.startswith(base):
                    target = target[len(base):]
                elif target.startswith("/"):
                    errors.append("%s : lien hors du site %s" % (rel, v))
                    continue
                else:
                    target = os.path.normpath(os.path.join(os.path.dirname(rel), target)).replace(os.sep, "/")
                    if target == ".":
                        target = ""
                fp = os.path.join(dist, target)
                if not (os.path.isfile(fp) or os.path.isfile(os.path.join(fp, "index.html"))):
                    errors.append("%s : lien cassé %s" % (rel, v))

    # 4. Budgets de poids (octets compressés gzip, comme servis par GitHub Pages ; voir docs/v2/PERFORMANCE_REPORT.md)
    BUDGETS = {"tools.js": 30000, "app.js": 20000, "search.js": 12000, "i18n.js": 9000, "styles.css": 10000, "pages.css": 10000,
               "storage.js": 2500, "halal.js": 2500, "hours.js": 3000, "consent.js": 3000, "data/restaurants.json": 120000, "data/meta.json": 10000}
    for f, limit in BUDGETS.items():
        fp = os.path.join(dist, f)
        if os.path.exists(fp):
            n = len(gzip.compress(open(fp, "rb").read(), 9))
            if n > limit:
                errors.append("budget de poids dépassé : %s %d o compressés (limite %d)" % (f, n, limit))
    for rel in pages:
        n = len(gzip.compress(open(os.path.join(dist, rel), "rb").read(), 9))
        if n > 40000:
            errors.append("budget de poids dépassé : %s %d o compressés (limite 40 000 par page HTML)" % (rel, n))

    # 5. Sitemap
    sm = open(os.path.join(dist, "sitemap.xml"), encoding="utf-8").read() if os.path.exists(os.path.join(dist, "sitemap.xml")) else ""
    locs = re.findall(r"<loc>([^<]+)</loc>", sm)
    if not locs:
        errors.append("sitemap.xml vide ou absent")
    for loc in locs:
        loc = html.unescape(loc)
        if site and not loc.startswith(site):
            errors.append("sitemap : adresse hors du site %s" % loc)
            continue
        rel = loc[len(site):]
        fp = rel + "index.html" if rel == "" or rel.endswith("/") else rel
        if fp not in pages:
            errors.append("sitemap : page absente %s" % loc)
        elif fp in noindex:
            errors.append("sitemap : page noindex listée %s" % loc)
        if "admin" in rel:
            errors.append("sitemap : page interne %s" % loc)

    # Doublons de messages : une seule ligne par message
    errors = sorted(set(errors))
    for w in warnings:
        print("Avertissement : " + w)
    for x in errors[:200]:
        print("ERREUR : " + x)
    print("Site contrôlé : %d pages, %d adresses dans le sitemap, %d erreur(s)" % (len(pages), len(locs), len(errors)))
    return 1 if errors else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(args[0] if args else "dist", recette="--recette" in sys.argv))
