#!/usr/bin/env python3
"""Pages que Google peut lire : une page par restaurant, par ville ou arrondissement, par type de cuisine,
plus le plan du site (sitemap.xml). À lancer après scripts/build_web.sh, sur le dossier qu'il a préparé.

  python3 scripts/build_seo.py --dist dist
  python3 scripts/build_seo.py --dist dist --no-geocode      (sans réseau, pour un test local)

L'appli (carte, filtres) reste la page d'accueil ; ces pages s'y ajoutent et renvoient vers elle.
Ville et arrondissement manquants dans OpenStreetMap sont complétés par géocodage inverse
(Géoplateforme de l'IGN, à défaut geo.api.gouv.fr), gardé en cache dans data/geo_cache.json.
Aucune dépendance externe : Python 3 et Node (pour relire les horaires avec www/hours.js).
"""
import argparse
import datetime as dt
import html
import json
import math
import os
import random
import re
import subprocess
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEPS = ["75", "92", "93", "94"]
DEP_NAME = {"75": "Paris", "92": "Hauts-de-Seine", "93": "Seine-Saint-Denis", "94": "Val-de-Marne"}
DEP_SLUG = {"75": "paris", "92": "hauts-de-seine", "93": "seine-saint-denis", "94": "val-de-marne"}
DEP_IN = {"75": "à Paris", "92": "dans les Hauts-de-Seine", "93": "en Seine-Saint-Denis", "94": "dans le Val-de-Marne"}
DEP_OF = {"75": "de Paris", "92": "des Hauts-de-Seine", "93": "de Seine-Saint-Denis", "94": "du Val-de-Marne"}

# clé de l'appli -> (adresse de la page, libellé court, titre au pluriel, famille). Pas de page pour « autre ».
# Familles : « monde » (cuisines par pays) et « classique » (type de plat : pizza, kebab, burger, poulet frit…).
# Un restaurant peut être dans les deux (un italien qui sert des pizzas).
CUISINES = {
    "marocaine": ("marocain", "Marocaine", "Restaurants marocains halal", "monde"),
    "algerienne": ("algerien", "Algérienne", "Restaurants algériens halal", "monde"),
    "tunisienne": ("tunisien", "Tunisienne", "Restaurants tunisiens halal", "monde"),
    "egyptienne": ("egyptien", "Égyptienne", "Restaurants égyptiens halal", "monde"),
    "libanaise": ("libanais", "Libanaise", "Restaurants libanais halal", "monde"),
    "syrienne": ("syrien", "Syrienne", "Restaurants syriens halal", "monde"),
    "palestinienne": ("palestinien", "Palestinienne", "Restaurants palestiniens halal", "monde"),
    "irakienne": ("irakien", "Irakienne", "Restaurants irakiens halal", "monde"),
    "yemenite": ("yemenite", "Yéménite", "Restaurants yéménites halal", "monde"),
    "turque": ("turc", "Turque", "Restaurants turcs halal", "monde"),
    "kurde": ("kurde", "Kurde", "Restaurants kurdes halal", "monde"),
    "iranienne": ("iranien", "Iranienne", "Restaurants iraniens halal", "monde"),
    "afghane": ("afghan", "Afghane", "Restaurants afghans halal", "monde"),
    "indienne": ("indien", "Indienne", "Restaurants indiens halal", "monde"),
    "pakistanaise": ("pakistanais", "Pakistanaise", "Restaurants pakistanais halal", "monde"),
    "bangladaise": ("bangladais", "Bangladaise", "Restaurants bangladais halal", "monde"),
    "srilankaise": ("sri-lankais", "Sri-lankaise", "Restaurants sri-lankais halal", "monde"),
    "nepalaise": ("nepalais-tibetain", "Népalaise & tibétaine", "Restaurants népalais et tibétains halal", "monde"),
    "chinoise": ("chinois", "Chinoise", "Restaurants chinois halal", "monde"),
    "japonaise": ("japonais", "Japonaise", "Restaurants japonais halal", "monde"),
    "coreenne": ("coreen", "Coréenne", "Restaurants coréens halal", "monde"),
    "thai": ("thailandais", "Thaïlandaise", "Restaurants thaïlandais halal", "monde"),
    "vietnamienne": ("vietnamien", "Vietnamienne", "Restaurants vietnamiens halal", "monde"),
    "asiatique": ("asiatique", "Asiatique", "Autres restaurants asiatiques halal", "monde"),
    "senegalaise": ("senegalais", "Sénégalaise", "Restaurants sénégalais halal", "monde"),
    "ivoirienne": ("ivoirien", "Ivoirienne", "Restaurants ivoiriens halal", "monde"),
    "malienne": ("malien", "Malienne", "Restaurants maliens halal", "monde"),
    "ethiopienne": ("ethiopien", "Éthiopienne", "Restaurants éthiopiens halal", "monde"),
    "comorienne": ("comorien", "Comorienne", "Restaurants comoriens halal", "monde"),
    "africaine": ("africain", "Africaine", "Autres restaurants africains halal", "monde"),
    "mauricienne": ("mauricien", "Mauricienne", "Restaurants mauriciens halal", "monde"),
    "antillaise": ("antillais", "Antillaise", "Restaurants antillais halal", "monde"),
    "francaise": ("francais", "Française", "Restaurants français halal", "monde"),
    "italienne": ("italien", "Italienne", "Restaurants italiens halal", "monde"),
    "caucasienne": ("caucase-asie-centrale", "Caucase & Asie centrale", "Cuisines du Caucase et d'Asie centrale halal", "monde"),
    "americaine": ("americain", "Américaine", "Restaurants américains halal", "monde"),
    "mexicaine": ("mexicain", "Mexicaine", "Restaurants mexicains halal", "monde"),
    # Les classiques, par type de plat
    "pizza": ("pizza", "Pizza", "Pizzerias halal", "classique"),
    "kebab": ("kebab", "Kebab", "Kebabs halal", "classique"),
    "burger": ("burger", "Burgers", "Burgers halal", "classique"),
    "poulet": ("poulet-frit", "Poulet frit", "Poulet frit halal", "classique"),
    "tacos": ("tacos", "Tacos", "Tacos halal", "classique"),
    "sandwich": ("sandwich", "Sandwichs & wraps", "Sandwichs et wraps halal", "classique"),
    "pates": ("pates", "Pâtes", "Pâtes halal", "classique"),
    "sushi": ("sushi", "Sushis", "Sushis halal", "classique"),
    "grillades": ("grillades-steakhouse", "Grillades & steakhouse", "Grillades et steakhouses halal", "classique"),
    "couscous": ("couscous-tajine", "Couscous & tajine", "Couscous et tajines halal", "classique"),
    "brunch": ("brunch", "Brunch & petit-déj", "Brunchs halal", "classique"),
    "crepes": ("crepes", "Crêpes & galettes", "Crêperies halal", "classique"),
    "salades": ("salades-bowls", "Salades & bowls", "Salades et bowls halal", "classique"),
    "poisson": ("poisson", "Poisson & fruits de mer", "Poisson et fruits de mer halal", "classique"),
    "desserts": ("desserts", "Desserts & pâtisseries", "Desserts et pâtisseries halal", "classique"),
    "glaces": ("glaces", "Glaces", "Glaciers halal", "classique"),
    "salon_the": ("salon-de-the", "Salon de thé & café", "Salons de thé et cafés halal", "classique"),
    "autre": (None, "Autre", None, None),
}
LEVEL = {"certifie": "Halal certifié", "declare": "Halal signalé", "non_verifie": "Halal à confirmer"}
LEVEL_HELP = {
    "declare": "Signalé halal par le restaurant ou par les contributeurs OpenStreetMap. Aucun certificat connu : demandez sur place si besoin.",
    "non_verifie": "Information incomplète : à confirmer sur place.",
}
PRICE = {"lt15": "Moins de 15 €", "15-30": "15 à 30 €", "gt30": "Plus de 30 €"}
PRICE_RANGE = {"lt15": "€", "15-30": "€€", "gt30": "€€€"}
DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
DAYS_SHORT = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
SCHEMA_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
          "novembre", "décembre"]

# Sélections : (adresse, titre court, titre de page, icône, filtre)
def _late(it):
    w = it.get("_week")
    return bool(w) and any(b > 1440 or (a == 0 and b >= 1440) for day in w for a, b in day)


SELECTIONS = [
    ("tables-gastronomiques", "Tables gastronomiques", "Tables halal gastronomiques", "star", lambda it: bool(it.get("gastro"))),
    ("a-table", "Restaurants à table", "Restaurants halal où l’on mange à table", "map", lambda it: it.get("type") == "restaurant"),
    ("ouverts-tard", "Ouverts après minuit", "Restaurants halal ouverts après minuit", "clock", _late),
    ("100-halal", "100 % halal", "Restaurants 100 % halal", "star", lambda it: bool(it.get("halalOnly"))),
    ("dimanche", "Ouverts le dimanche", "Restaurants halal ouverts le dimanche", "clock",
     lambda it: bool(it.get("_week")) and bool(it["_week"][6])),
    ("terrasse", "Avec terrasse", "Restaurants halal avec terrasse", "sun", lambda it: it.get("terrace") is True),
    ("livraison", "Livraison", "Restaurants halal qui livrent", "route", lambda it: it.get("delivery") is True),
]
MIN_SELECTION = 3


def photo(ph, w, h):
    """URL d'une photo Pexels recadrée, et sa version écran haute densité."""
    base = "https://images.pexels.com/photos/%d/pexels-photo-%d.jpeg?auto=compress&cs=tinysrgb&fit=crop" % (ph["id"], ph["id"])
    return "%s&w=%d&h=%d" % (base, w, h), "%s&w=%d&h=%d" % (base, w * 2, h * 2)


def img_tag(ph, w, h, cls="", eager=False):
    src, src2 = photo(ph, w, h)
    return '<img class="%s" src="%s" srcset="%s 2x" width="%d" height="%d" alt="%s" %s decoding="async">' % (
        cls, e(src), e(src2), w, h, e(ph.get("alt", "")), 'fetchpriority="high"' if eager else 'loading="lazy"')


MIN_LOCALITY = 2          # une page par ville à partir de 2 restaurants
MIN_CUISINE_LOCALITY = 3  # « Burgers halal à Paris 11e » à partir de 3
NEARBY_KM = 1.5

GEOPF = "https://data.geopf.fr/geocodage/reverse"
GEOAPI = "https://geo.api.gouv.fr/communes"
USER_AGENT = "Tayyib/1.0 (annuaire de restaurants halal; https://github.com/%s)" % os.environ.get(
    "GITHUB_REPOSITORY", "tayyib")

e = lambda s: html.escape(str(s), quote=True)


def slugify(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "restaurant"


def a_loc(name):
    """« à Montreuil », « aux Lilas », « au Kremlin-Bicêtre »."""
    if name.startswith("Les "):
        return "aux " + name[4:]
    if name.startswith("Le "):
        return "au " + name[3:]
    return "à " + name


def fr_date(iso):
    try:
        d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return ""
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


# ---------------------------------------------------------------- géocodage inverse

def http_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def reverse(lat, lon):
    """{cp, city, citycode, src} ; {} si aucun résultat ; exception si le service ne répond pas."""
    errors = []
    try:
        j = http_json(GEOPF + "?" + urllib.parse.urlencode({"lat": lat, "lon": lon, "limit": 1, "index": "address"}))
        feats = j.get("features") or []
        if feats:
            p = feats[0].get("properties") or {}
            if p.get("postcode") or p.get("city"):
                return {"cp": p.get("postcode"), "city": p.get("city"), "citycode": p.get("citycode"), "src": "geopf"}
    except Exception as ex:  # noqa: BLE001 — on essaie le second service
        errors.append(ex)
    try:
        j = http_json(GEOAPI + "?" + urllib.parse.urlencode({
            "lat": lat, "lon": lon, "type": "arrondissement-municipal,commune-actuelle",
            "fields": "nom,code,codesPostaux", "format": "json"}))
        if j:
            best = next((c for c in j if str(c.get("code", "")).startswith("751") and c.get("code") != "75056"), j[0])
            cps = best.get("codesPostaux") or []
            name = best.get("nom") or ""
            if best.get("code", "").startswith("751"):
                name = "Paris"
            return {"cp": cps[0] if len(cps) == 1 else None, "city": name, "citycode": best.get("code"), "src": "geoapi"}
        return {}
    except Exception as ex:  # noqa: BLE001
        errors.append(ex)
    if len(errors) == 2:
        raise errors[-1]
    return {}


def geocode(items, cache_path, enabled, budget):
    try:
        with open(cache_path, encoding="utf-8") as f:
            cache = json.load(f).get("items", {})
    except (OSError, ValueError):
        cache = {}
    ids = {it["id"] for it in items}
    cache = {k: v for k, v in cache.items() if k in ids}
    asked = done = failures = 0
    for it in items:
        c = cache.get(it["id"])
        if c and abs(c.get("lat", 0) - it["lat"]) < 3e-4 and abs(c.get("lon", 0) - it["lon"]) < 3e-4:
            continue
        if not enabled or asked >= budget or failures >= 5:
            continue
        asked += 1
        try:
            r = reverse(it["lat"], it["lon"])
        except Exception as ex:  # noqa: BLE001
            failures += 1
            print("Géocodage impossible pour %s : %s" % (it["id"], ex), file=sys.stderr)
            continue
        failures = 0
        r.update({"lat": it["lat"], "lon": it["lon"]})
        cache[it["id"]] = r
        done += 1
        time.sleep(0.06)  # bien en dessous de la limite de 50 requêtes par seconde
    if enabled:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump({"note": "Ville et code postal déduits des coordonnées (Géoplateforme IGN / geo.api.gouv.fr). "
                               "Fichier tenu à jour automatiquement.",
                       "items": dict(sorted(cache.items()))}, f, ensure_ascii=False, indent=0)
            f.write("\n")
        print("Géocodage : %d nouveaux lieux, %d en cache" % (done, len(cache)))
        if failures >= 5:
            print("::warning::Géocodage interrompu (service injoignable) ; les pages utilisent les infos disponibles.")
    return cache


# ---------------------------------------------------------------- lieux (ville / arrondissement)

def paris_arr(cp):
    if not cp:
        return None
    cp = str(cp).strip()
    if cp == "75116":
        return 16
    m = re.fullmatch(r"750(\d\d)", cp)
    if m and 1 <= int(m.group(1)) <= 20:
        return int(m.group(1))
    return None


def clean_city(city):
    city = re.sub(r"\s+", " ", str(city or "")).strip()
    city = re.sub(r"\s+La Plaine$", "", city)
    return city


def locality_of(it, geo):
    """(clé, nom affiché) ou None si la ville n'est pas connue avec assez de certitude."""
    dep = it["dep"]
    g = geo.get(it["id"]) or {}
    if g.get("cp") and not str(g["cp"]).startswith(dep):
        g = {}  # point en limite de département : on garde le département de la fiche
    if dep == "75":
        arr = paris_arr(it.get("cp")) or paris_arr(g.get("cp"))  # le code postal saisi dans OSM d'abord
        if arr:
            nth = "1er" if arr == 1 else "%de" % arr
            return "paris-" + nth, "Paris " + nth
        return None
    city = clean_city(g.get("city"))
    if not city:
        cp = str(it.get("cp") or "")
        if it.get("city") and (not cp or cp.startswith(dep)):
            city = clean_city(it["city"])
    if not city or city.lower().startswith("paris"):
        return None
    return slugify(city), city


# ---------------------------------------------------------------- horaires

def fmt_min(m):
    m %= 1440
    return "%02d:%02d" % (m // 60, m % 60)


def spans_txt(spans):
    if not spans:
        return "Fermé"
    spans = sorted(spans)
    if len(spans) == 1 and spans[0][0] == 0 and spans[0][1] >= 1440:
        return "24 h/24"
    return ", ".join("%s–%s" % (fmt_min(a), fmt_min(b)) for a, b in spans)


def week_groups(week):
    groups = []
    for d in range(7):
        txt = spans_txt(week[d])
        if groups and groups[-1][2] == txt:
            groups[-1][1] = d
        else:
            groups.append([d, d, txt])
    return groups


def group_label(g):
    if g[0] == g[1]:
        return DAYS_SHORT[g[0]]
    return "%s–%s" % (DAYS_SHORT[g[0]], DAYS_SHORT[g[1]])


def hours_summary(week):
    if not week:
        return ""
    groups = week_groups(week)
    if len(groups) == 1:
        return "Tous les jours : " + groups[0][2]
    parts = ["%s %s" % (group_label(g), g[2]) for g in groups[:2]]
    return " · ".join(parts) + (" …" if len(groups) > 2 else "")


def opening_spec(week):
    out = []
    for g in week_groups(week):
        days = ["https://schema.org/" + SCHEMA_DAYS[d] for d in range(g[0], g[1] + 1)]
        for a, b in sorted(week[g[0]]):
            closes = "23:59" if a == 0 and b >= 1440 else fmt_min(b)
            out.append({"@type": "OpeningHoursSpecification", "dayOfWeek": days, "opens": fmt_min(a), "closes": closes})
    return out


def load_weeks(data_path):
    try:
        r = subprocess.run(["node", os.path.join(ROOT, "scripts", "week.js"), data_path],
                           capture_output=True, text=True, timeout=60, check=True)
        return json.loads(r.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as ex:
        print("::warning::Horaires non lus (%s) : texte brut affiché" % ex, file=sys.stderr)
        return {}


# ---------------------------------------------------------------- gabarit HTML

class Site:
    ads_client = ""
    ads_slot = ""
    contact = ""
    form = ""
    guides = []

    def __init__(self, url, updated, verification, donate):
        self.url = url if url.endswith("/") else url + "/"
        self.base = urllib.parse.urlparse(self.url).path or "/"
        if not self.base.endswith("/"):
            self.base += "/"
        self.updated = updated
        self.verification = verification
        self.donate = donate

    def href(self, path=""):
        return self.base + path

    def abs(self, path=""):
        return self.url + path


ICONS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true">
<symbol id="i-logo" viewBox="0 0 32 32"><rect x="7" y="7" width="18" height="18" rx="1"/><rect x="7" y="7" width="18" height="18" rx="1" transform="rotate(45 16 16)"/><circle cx="16" cy="16" r="3" style="fill:var(--surface)"/></symbol>
<symbol id="i-map" viewBox="0 0 24 24"><path d="M9 4 3 6.2v13.6l6-2.2 6 2.2 6-2.2V4l-6 2.2L9 4zM9 4v13.6M15 6.2v13.6"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.2"/></symbol>
<symbol id="i-phone" viewBox="0 0 24 24"><path d="M6.5 3.5h3l1.6 4.4-2 1.3a10.5 10.5 0 0 0 5.7 5.7l1.3-2 4.4 1.6v3a2 2 0 0 1-2 2A15.5 15.5 0 0 1 4.5 5.5a2 2 0 0 1 2-2z"/></symbol>
<symbol id="i-route" viewBox="0 0 24 24"><path d="M3.5 11 20.5 3.5 13 20.5l-2-7.5z"/></symbol>
<symbol id="i-globe" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.4 2.4 3.5 5.3 3.5 8.5s-1.1 6.1-3.5 8.5c-2.4-2.4-3.5-5.3-3.5-8.5S9.6 5.9 12 3.5z"/></symbol>
<symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></symbol>
<symbol id="i-star" viewBox="0 0 24 24"><path d="m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.8l-5.2 2.8 1-5.8-4.3-4.1 5.9-.8z"/></symbol>
<symbol id="i-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/></symbol>
<symbol id="i-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></symbol>
<symbol id="i-locate" viewBox="0 0 24 24"><circle cx="12" cy="12" r="6.5"/><circle cx="12" cy="12" r="2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3"/></symbol>
<symbol id="i-download" viewBox="0 0 24 24"><path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/></symbol>
<symbol id="i-list" viewBox="0 0 24 24"><path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r=".9"/><circle cx="4.5" cy="12" r=".9"/><circle cx="4.5" cy="18" r=".9"/></symbol>
<symbol id="i-plus" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></symbol>
<symbol id="i-heart" viewBox="0 0 24 24"><path d="M12 19.5s-7-4.3-7-9.6A3.9 3.9 0 0 1 12 7.6a3.9 3.9 0 0 1 7 2.3c0 5.3-7 9.6-7 9.6z"/></symbol>
</svg>"""


def ad_slot(site):
    """Emplacement publicitaire : rien n'est affiché tant que AdSense n'est pas configuré dans config.js."""
    if not site.ads_client:
        return ""
    return ('<aside class="ad" aria-label="Publicité"><span class="ad-label">Publicité</span>'
            '<ins class="adsbygoogle" style="display:block" data-ad-client="%s"%s data-ad-format="auto" '
            'data-full-width-responsive="true"></ins><script>(adsbygoogle = window.adsbygoogle || []).push({});</script></aside>') % (
        e(site.ads_client), (' data-ad-slot="%s"' % e(site.ads_slot)) if site.ads_slot else "")


def donate_box(site):
    """Encart « Soutenir Tayyib », affiché dès qu'un lien PayPal est renseigné dans config.js."""
    if not site.donate:
        return ""
    return ('<section class="don" aria-labelledby="h-don"><div><p class="kicker">Soutenir</p><h2 id="h-don">Tayyib est gratuit et indépendant</h2>'
            '<p>Pas de compte, pas d’abonnement. Un don, même petit, aide à garder la liste à jour et à ajouter de nouvelles adresses.</p></div>'
            '<a class="btn btn-don" href="%s" target="_blank" rel="noopener">%s<span>Faire un don avec PayPal</span></a></section>') % (
        e(site.donate), icon("heart"))


def icon(name):
    return '<svg aria-hidden="true"><use href="#i-%s"/></svg>' % name


def page(site, path, title, desc, body, crumbs=None, jsonld=None, index=True, wide=False, scripts="", foot_extra=""):
    """path : adresse relative au site (« halal/montreuil/ ») ; crumbs : [(libellé, path ou None)]."""
    lds = list(jsonld or [])
    crumb_html = ""
    if crumbs:
        lds.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            dict({"@type": "ListItem", "position": i + 1, "name": label}, **({"item": site.abs(p)} if p is not None else {}))
            for i, (label, p) in enumerate(crumbs)]})
        crumb_html = '<nav class="crumbs" aria-label="Fil d’Ariane"><ol>' + "".join(
            "<li>%s</li>" % ('<a href="%s">%s</a>' % (e(site.href(p)), e(label)) if p is not None and i < len(crumbs) - 1
                             else '<span aria-current="page">%s</span>' % e(label))
            for i, (label, p) in enumerate(crumbs)) + "</ol></nav>"
    ld_html = "".join('<script type="application/ld+json">%s</script>\n' % json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
                      for x in lds)
    donate = ('<a class="btn btn-saffron" href="%s" target="_blank" rel="noopener">%s<span>Soutenir Tayyib</span></a>'
              % (e(site.donate), icon("heart"))) if site.donate else ""
    return """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}<link rel="canonical" href="{canonical}">
{verif}<meta name="theme-color" content="#0B6B5A" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0C1412" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og}">
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="Tayyib">
<link rel="icon" href="{base}icons/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="{base}icons/apple-touch-icon.png">
<link rel="manifest" href="{base}manifest.webmanifest">
<link rel="stylesheet" href="{base}styles.css">
<link rel="stylesheet" href="{base}pages.css">
{ads_head}<script>
  try {{ var th = JSON.parse(localStorage.getItem('tayyib.theme') || '"auto"');
    if (th === 'light' || th === 'dark') document.documentElement.setAttribute('data-theme', th); }} catch (e) {{}}
</script>
{ld}</head>
<body class="page">
{icons}
<header class="p-bar">
  <a class="brand" href="{base}" aria-label="Tayyib, accueil">
    <svg class="logo" aria-hidden="true"><use href="#i-logo"/></svg>
    <span class="brand-text"><span class="wordmark">Tayyib</span><span class="tagline">Restos halal · Paris &amp; petite couronne</span></span>
  </a>
  <nav class="p-nav" aria-label="Menu principal"><a href="{base}carte/">Carte</a><a href="{base}halal/">Villes et cuisines</a><a href="{base}guides/">Guides</a><a href="{base}proposer/">Proposer un resto</a></nav>
  <a class="btn btn-primary p-open" href="{base}carte/">{map_icon}<span>Ouvrir la carte</span></a>
</header>
<main class="p-main{wide}">
{crumbs}
{body}
{ad_bottom}
</main>
<footer class="p-foot">
  <nav class="p-foot-links" aria-label="Parcourir">
    <a href="{base}halal/">Toutes les villes et cuisines</a>
    <a href="{base}halal/paris/">Paris</a>
    <a href="{base}halal/hauts-de-seine/">Hauts-de-Seine</a>
    <a href="{base}halal/seine-saint-denis/">Seine-Saint-Denis</a>
    <a href="{base}halal/val-de-marne/">Val-de-Marne</a>
    <a href="{base}guides/">Guides</a>
    <a href="{base}proposer/">Proposer un restaurant</a>
  </nav>
  {donate}
  <p>Liste issue d’<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> (licence ODbL), mise à jour chaque semaine{updated}. L’information halal indiquée n’est pas une certification : en cas de doute, demandez sur place.</p>
  {foot_extra}<p><a href="{base}mentions-legales.html">Mentions légales</a> · <a href="{base}confidentialite.html">Confidentialité</a></p>
</footer>
{scripts}</body>
</html>
""".format(
        title=e(title), desc=e(desc), canonical=e(site.abs(path)), og=e(site.abs("icons/og.png")),
        robots="" if index else '<meta name="robots" content="noindex, follow">\n',
        verif=('<meta name="google-site-verification" content="%s">\n' % e(site.verification)) if site.verification else "",
        base=e(site.base), ld=ld_html, icons=ICONS, map_icon=icon("map"), crumbs=crumb_html, body=body,
        donate=donate, updated=(" (dernière modification le %s)" % e(site.updated)) if site.updated else "",
        wide=" p-wide" if wide else "", scripts=scripts, foot_extra=foot_extra,
        ads_head=('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%s" crossorigin="anonymous"></script>\n'
                  % e(site.ads_client)) if site.ads_client else "",
        ad_bottom=ad_slot(site) if (path not in ("", "404.html", "proposer/")) else "")


# ---------------------------------------------------------------- contenu

def cuisine_labels(it):
    return [CUISINES.get(c, (None, c.replace("_", " ").capitalize(), None))[1] for c in it["cuisines"]]


def kind_of(it):
    if it.get("gastro"):
        return "restaurant gastronomique" if it.get("type") != "fast_food" else "restaurant"
    return "fast-food" if it.get("type") == "fast_food" else ("café" if it.get("type") == "cafe" else "restaurant")


def address_line(it):
    return ", ".join(x for x in [it.get("addr"), " ".join(x for x in [it.get("cp"), it.get("city")] if x)] if x)


def badges(it):
    b = ['<span class="lvl lvl-%s">%s</span>' % (e(it["halal"]), e(LEVEL.get(it["halal"], it["halal"])))]
    if it.get("halalOnly"):
        b.append('<span class="tag tag-strong">100 % halal</span>')
    for key, label in (("terrace", "Terrasse"), ("takeaway", "À emporter"), ("delivery", "Livraison")):
        if it.get(key) is True:
            b.append('<span class="tag">%s</span>' % label)
    if it.get("alcohol") is False:
        b.append('<span class="tag">Sans alcool</span>')
    return '<div class="tags">%s</div>' % "".join(b)


def card(site, it):
    meta = " · ".join(x for x in [", ".join(cuisine_labels(it)), PRICE.get(it.get("price"), "")] if x)
    where = address_line(it) or (it["_loc"][1] if it["_loc"] else DEP_NAME[it["dep"]])
    hrs = hours_summary(it.get("_week")) if it.get("_week") else ""
    return ('<li class="card"><a class="card-name" href="%s">%s</a><p class="card-meta">%s</p>%s'
            '<p class="card-line">%s<span>%s</span></p>%s%s</li>') % (
        e(site.href(it["_page"])), e(it["name"]), e(meta),
        ('<p class="card-note">%s</p>' % e(it["note"])) if it.get("note") else "", icon("pin"), e(where),
        ('<p class="card-line">%s<span>%s</span></p>' % (icon("clock"), e(hrs))) if hrs else "", badges(it))


def cards(site, items):
    return '<ul class="cards">%s</ul>' % "".join(card(site, it) for it in sorted(items, key=lambda x: x["name"].lower()))


def link_grid(links):
    """links : [(libellé, href, nombre)]"""
    return '<ul class="links">%s</ul>' % "".join(
        '<li><a href="%s"><span>%s</span><small>%s</small></a></li>' % (e(h), e(label), n) for label, h, n in links)


def count_txt(n):
    return "1 restaurant" if n == 1 else "%d restaurants" % n


def top_cuisines_txt(items, k=4):
    c = Counter(x for it in items for x in it["cuisines"] if x in CUISINES and CUISINES[x][0])
    parts = ["%s (%d)" % (CUISINES[key][1].lower(), n) for key, n in c.most_common(k)]
    return ", ".join(parts)


def restaurant_page(site, it, nearby, ctx):
    loc = it["_loc"]
    where_name = loc[1] if loc else DEP_NAME[it["dep"]]
    where_a = a_loc(where_name) if loc else DEP_IN[it["dep"]]
    kinds = cuisine_labels(it)
    label = it["name"] + ((" (%s)" % it["addr"]) if it.get("_dup") and it.get("addr") else "")
    title = "%s — %s halal %s | Tayyib" % (label, kind_of(it), where_a)
    desc = "%s, %s halal%s %s. Adresse, horaires, services et information halal." % (
        it["name"], kind_of(it), (" (%s)" % ", ".join(kinds).lower()) if kinds and kinds != ["Autre"] else "", where_a)
    addr = address_line(it)
    route = "https://www.google.com/maps/dir/?api=1&destination=%s,%s" % (it["lat"], it["lon"])
    actions = ['<a class="act act-primary" href="%s" target="_blank" rel="noopener">%s<span>Itinéraire</span></a>' % (e(route), icon("route"))]
    if it.get("phone"):
        actions.append('<a class="act" href="tel:%s">%s<span>Appeler</span></a>' % (e(re.sub(r"[^+\d]", "", it["phone"])), icon("phone")))
    if it.get("website"):
        actions.append('<a class="act" href="%s" target="_blank" rel="noopener nofollow">%s<span>Site web</span></a>' % (e(it["website"]), icon("globe")))
    q = urllib.parse.quote("%s %s" % (it["name"], it.get("city") or where_name))
    if it.get("reservation") and it.get("website"):
        actions.append('<a class="act" href="%s" target="_blank" rel="noopener nofollow">%s<span>Réserver</span></a>' % (e(it["website"]), icon("clock")))
    if it.get("delivery") or it.get("takeaway") or it.get("type") == "fast_food":
        actions.append('<a class="act" href="https://www.ubereats.com/fr/search?q=%s" target="_blank" rel="noopener nofollow">%s<span>Commander</span></a>' % (e(q), icon("download")))
    actions.append('<a class="act" href="https://www.google.com/maps/search/?api=1&amp;query=%s" target="_blank" rel="noopener nofollow">%s<span>Avis Google</span></a>' % (e(q), icon("star")))
    if it.get("menu"):
        actions.append('<a class="act" href="%s" target="_blank" rel="noopener nofollow">%s<span>La carte</span></a>' % (e(it["menu"]), icon("list")))
    actions.append('<a class="act" href="%scarte/#r-%s">%s<span>Voir sur la carte</span></a>' % (e(site.base), e(it["id"]), icon("map")))

    level = it["halal"]
    if level == "certifie":
        help_txt = "Certificat halal indiqué : %s." % it["cert"] if it.get("cert") else "Certificat halal indiqué."
    else:
        help_txt = LEVEL_HELP.get(level, "")

    def yn(v):
        if v is True or v == "yes":
            return "v-yes", "Oui"
        if v is False or v == "no":
            return "v-no", "Non"
        if v == "limited":
            return "v-limited", "Partiel"
        return "v-unknown", "Non renseigné"
    price = PRICE.get(it.get("price"))
    price_txt = ("%s par personne%s" % (price, " (estimé)" if it.get("priceEst") else "")) if price else "Non renseigné"
    attrs = [("Prix", ("" if price else "v-unknown", price_txt))] + [
        (label, yn(it.get(key))) for key, label in (
            ("terrace", "Terrasse"), ("takeaway", "Vente à emporter"), ("delivery", "Livraison"),
            ("reservation", "Réservation"), ("wheelchair", "Accès fauteuil roulant"), ("alcohol", "Alcool servi"))]

    week = it.get("_week")
    if week:
        hours_html = '<table class="week"><tbody>%s</tbody></table>' % "".join(
            "<tr><td>%s</td><td>%s</td></tr>" % (DAYS[d].capitalize(), e(spans_txt(week[d]))) for d in range(7))
    elif it.get("oh"):
        hours_html = '<p class="hint">Horaires tels qu’indiqués : %s</p>' % e(it["oh"])
    else:
        hours_html = '<p class="hint">Horaires non renseignés. Pensez à appeler avant de vous déplacer.</p>'

    more = []
    if loc and loc[0] in ctx["loc_pages"]:
        more.append(("Tous les restaurants halal " + a_loc(loc[1]), ctx["loc_pages"][loc[0]]))
        for c in it["cuisines"]:
            p = ctx["cl_pages"].get((loc[0], c))
            if p:
                more.append(("%s %s" % (CUISINES[c][2], a_loc(loc[1])), p))
    for c in it["cuisines"]:
        p = ctx["cuisine_pages"].get(c)
        if p:
            more.append(("%s à Paris et en petite couronne" % CUISINES[c][2], p))
    more.append(("Restaurants halal " + DEP_IN[it["dep"]], "halal/%s/" % DEP_SLUG[it["dep"]]))

    near_html = ""
    if nearby:
        near_html = '<section class="p-sec"><h2>À proximité</h2><ul class="near">%s</ul></section>' % "".join(
            '<li><a href="%s">%s</a><span>%s · %s</span></li>' % (
                e(site.href(o["_page"])), e(o["name"]), e(", ".join(cuisine_labels(o))),
                ("%d m" % round(d * 1000, -1)) if d < 1 else ("%.1f km" % d).replace(".", ","))
            for o, d in nearby)

    body = """<article class="resto">
<header class="p-head">
  <h1>{name}</h1>
  <p class="p-lead">{kind} halal {where_a}{cuis}</p>
  {note}
  <p class="addr">{pin}<span>{addr}</span></p>
  {badges}
</header>
<div class="d-actions">{actions}</div>
<section class="p-sec"><h2>Halal</h2><div class="halal-box"><span class="lvl lvl-{level}">{level_txt}</span>{only}<p>{help}</p>{hsrc}</div></section>
{plats}<section class="p-sec"><h2>Infos pratiques</h2><dl class="attrs">{attrs}</dl></section>
{ad}
<section class="p-sec"><h2>Horaires</h2>{hours}</section>
{near}
{don}
<section class="p-sec"><h2>Voir aussi</h2><ul class="p-more">{more}</ul></section>
<p class="src"><span>Fiche {src}</span><a href="{report}">Signaler une erreur</a><a href="https://www.openstreetmap.org/{osm}" target="_blank" rel="noopener">Corriger sur OpenStreetMap</a></p>
</article>""".format(
        name=e(it["name"]), kind=e(kind_of(it).capitalize()), where_a=e(where_a),
        cuis=e(" · " + ", ".join(kinds)) if kinds and kinds != ["Autre"] else "",
        pin=icon("pin"), addr=e(addr or "Adresse non renseignée (%s) : voir la position sur la carte" % where_name),
        badges=badges(it), actions="".join(actions), level=e(level), level_txt=e(LEVEL.get(level, level)),
        only='<strong>100 % halal</strong>' if it.get("halalOnly") else "", help=e(help_txt),
        note=('<p class="p-note">%s</p>' % e(it["note"])) if it.get("note") else "",
        hsrc=('<p>Information halal relevée par : <a href="%s" target="_blank" rel="noopener nofollow">%s</a></p>' % (
            e(it["src"]), e(it.get("srcName") or "source"))) if it.get("src") else "",
        attrs="".join('<div><dt>%s</dt><dd class="%s">%s</dd></div>' % (e(a), e(c), e(v)) for a, (c, v) in attrs),
        hours=hours_html, near=near_html, ad=ad_slot(site), don=donate_box(site), report=e(site.href("proposer/")),
        plats=('<section class="p-sec"><h2>Spécialités</h2><p>%s</p></section>' % e(", ".join(it["plats"]))) if it.get("plats") else "",
        more="".join('<li><a href="%s">%s</a></li>' % (e(site.href(p)), e(label)) for label, p in more),
        src="ajoutée par l’équipe Tayyib" if it.get("manual") else "issue d’OpenStreetMap",
        osm=e(it.get("osm") or ""))
    if it.get("manual") or not it.get("osm"):
        body = body.replace('<a href="https://www.openstreetmap.org/" target="_blank" rel="noopener">Corriger sur OpenStreetMap</a>', "")

    ld = {"@context": "https://schema.org", "@type": "FastFoodRestaurant" if it.get("type") == "fast_food" else "Restaurant",
          "name": it["name"], "url": site.abs(it["_page"]),
          "geo": {"@type": "GeoCoordinates", "latitude": it["lat"], "longitude": it["lon"]},
          "address": {k: v for k, v in {"@type": "PostalAddress", "streetAddress": it.get("addr"),
                                        "postalCode": it.get("cp") or (it.get("_geo") or {}).get("cp"),
                                        "addressLocality": it.get("city") or ("Paris" if it["dep"] == "75" else (loc[1] if loc else None)),
                                        "addressRegion": "Île-de-France", "addressCountry": "FR"}.items() if v}}
    if kinds and kinds != ["Autre"]:
        ld["servesCuisine"] = [k for k in kinds if k != "Autre"]
    if it.get("phone"):
        ld["telephone"] = it["phone"]
    if it.get("website"):
        ld["sameAs"] = it["website"]
    if it.get("price") and not it.get("priceEst"):
        ld["priceRange"] = PRICE_RANGE[it["price"]]
    if it.get("reservation") is not None:
        ld["acceptsReservations"] = bool(it["reservation"])
    if week:
        spec = opening_spec(week)
        if spec:
            ld["openingHoursSpecification"] = spec

    crumbs = [("Tayyib", ""), (DEP_NAME[it["dep"]], "halal/%s/" % DEP_SLUG[it["dep"]])]
    if loc and loc[0] in ctx["loc_pages"] and loc[1] != DEP_NAME[it["dep"]]:
        crumbs.append((loc[1], ctx["loc_pages"][loc[0]]))
    crumbs.append((it["name"], it["_page"]))
    return page(site, it["_page"], title, desc, body, crumbs, [ld], index=it["_index"])


SYNONYMS = {
    "marocaine": ["marocain", "maroc", "tajine", "pastilla", "rfissa", "harira"],
    "algerienne": ["algérien", "algérie", "chorba", "rechta"],
    "tunisienne": ["tunisien", "tunisie", "brik", "lablabi"],
    "couscous": ["couscous", "tajine", "berbère"],
    "libanaise": ["libanais", "liban", "mezze", "mezzé", "falafel", "houmous", "man'ouché"],
    "syrienne": ["syrien", "syrie"],
    "turque": ["turc", "turquie", "pide", "lahmacun", "iskender"],
    "afghane": ["afghan", "kaboul", "mantu"],
    "iranienne": ["iranien", "persan", "perse"],
    "irakienne": ["irakien", "irak"],
    "yemenite": ["yéménite", "yémen", "mandi"],
    "palestinienne": ["palestinien", "palestine", "musakhan"],
    "indienne": ["indien", "inde", "naan", "biryani", "curry", "tandoori", "cheese naan", "butter chicken"],
    "pakistanaise": ["pakistanais", "pakistan", "karahi", "biryani"],
    "chinoise": ["chinois", "chine", "dim sum", "raviolis", "ouïghour"],
    "japonaise": ["japonais", "japon", "sushi", "ramen", "katsu"],
    "coreenne": ["coréen", "corée", "bibimbap", "poulet coréen"],
    "thai": ["thaï", "thai", "thaïlandais", "pad thaï"],
    "vietnamienne": ["vietnamien", "pho", "bo bun", "banh mi"],
    "asiatique": ["asiatique", "wok", "nouilles"],
    "senegalaise": ["sénégalais", "thiéboudienne", "yassa", "mafé"],
    "ivoirienne": ["ivoirien", "attiéké", "alloco"],
    "africaine": ["africain", "afrique", "jollof"],
    "antillaise": ["antillais", "créole", "accras", "colombo"],
    "mauricienne": ["mauricien", "maurice", "dholl puri"],
    "francaise": ["français", "gastronomique", "bistrot", "brasserie", "crêpe", "galette"],
    "italienne": ["italien", "pâtes", "pasta", "risotto"],
    "grillades": ["grillades", "grill", "steakhouse", "viande", "brochettes", "barbecue", "côte de bœuf"],
    "kebab": ["kebab", "doner", "döner", "grec", "shawarma", "chawarma", "dürüm"],
    "burger": ["burger", "smash", "hamburger"],
    "poulet": ["poulet frit", "poulet", "chicken", "wings", "tenders", "crispy", "nuggets"],
    "pizza": ["pizza", "pizzeria"],
    "tacos": ["tacos", "mexicain", "burrito"],
    "sandwich": ["sandwich", "panini", "wrap"],
    "desserts": ["dessert", "pâtisserie", "gâteau", "gaufre", "baklava", "donut"],
    "glaces": ["glace", "glacier", "sorbet"],
    "salon_the": ["salon de thé", "thé", "café", "bubble tea"],
    "brunch": ["brunch", "petit-déjeuner", "petit déj", "pancakes"],
    "crepes": ["crêpe", "crêperie", "galette"],
    "pates": ["pâtes", "pasta", "lasagnes"],
    "sushi": ["sushi", "maki", "california"],
    "salades": ["salade", "bowl", "poke", "healthy"],
    "poisson": ["poisson", "fruits de mer", "crevettes", "fish"],
    "mexicaine": ["mexicain", "burrito", "quesadilla"],
    "americaine": ["américain", "diner"],
}


def carte_page(site, app_html):
    """La même appli, servie depuis /carte/ : chemins relatifs remontés d'un dossier."""
    s = re.sub(r'(href|src)="\./"', r'\1="../"', app_html)
    s = re.sub(r'(href|src)="(?!https?:|#|/|data:|mailto:|tel:|\.\./)([^"]+)"', r'\1="../\2"', s)
    s = s.replace('<script src="../config.js"></script>', '<script>window.TAYYIB_ROOT = \'../\';</script>\n<script src="../config.js"></script>', 1)
    s = re.sub(r"<title>.*?</title>", "<title>Carte des restaurants halal à Paris et en petite couronne | Tayyib</title>", s, count=1)
    s = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % e(site.abs("carte/")), s, count=1)
    s = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % e(site.abs("carte/")), s, count=1)
    return s


def is_table(it):
    """Restaurant où l'on mange à table, dont la cuisine n'est pas de la street food."""
    if it.get("gastro"):
        return True
    if it.get("type") != "restaurant":
        return False
    fams = {CUISINES.get(c, (None, None, None, None))[3] for c in it["cuisines"]}
    return "monde" in fams


def table_score(it):
    return (3 if it.get("gastro") else 0) + (1 if it.get("note") else 0) + (1 if it.get("addr") else 0) + (1 if it.get("_week") else 0) + \
        (1 if it.get("phone") or it.get("website") else 0) + (1 if it.get("src") else 0)


def table_card(site, it):
    loc = it["_loc"][1] if it["_loc"] else DEP_NAME[it["dep"]]
    cuis = ", ".join(c for c in cuisine_labels(it) if c != "Autre")
    note = it.get("note") or ""
    return ('<li class="tcard"><a href="%s"><span class="tc-kicker">%s</span><strong class="tc-name">%s</strong>'
            '<span class="tc-meta">%s</span>%s<span class="tc-more">Voir la fiche</span></a></li>') % (
        e(site.href(it["_page"])), e("Table gastronomique" if it.get("gastro") else "À table"), e(it["name"]),
        e(" · ".join(x for x in [cuis, loc] if x)), ('<span class="tc-note">%s</span>' % e(note)) if note else "")


def photo_tiles(site, keys, by_cuisine, cuisine_pages, photos, w, h, cls):
    out = []
    for c in keys:
        out.append('<li><a class="tile %s" href="%s">%s<span class="tile-txt"><strong>%s</strong><small>%s</small></span></a></li>' % (
            cls, e(site.href(cuisine_pages[c])), img_tag(photos[c], w, h, "tile-img"),
            e(CUISINES[c][1]), e(count_txt(len(by_cuisine[c])))))
    return '<ul class="tiles %s">%s</ul>' % (cls, "".join(out))


def text_links(links):
    """Liste sobre : libellé et nombre, sans boutons."""
    return '<ul class="tlinks">%s</ul>' % "".join(
        '<li><a href="%s">%s</a> <small>%s</small></li>' % (e(h), e(label), n) for label, h, n in links)


def home_page(site, items, ctx, by_cuisine, by_loc, loc_name, sel_pages, sel_items, photos, dist, guides=(), events=None):
    loc_pages, cuisine_pages, cl_pages = ctx["loc_pages"], ctx["cuisine_pages"], ctx["cl_pages"]
    n = len(items)
    loc_count = {k: len(its) for (k, _n), its in by_loc.items()}

    # « Où ? »
    paris = sorted([k for k in loc_pages if k.startswith("paris-")], key=paris_sort)
    opts = ['<option value="">Partout</option>', '<optgroup label="Paris">']
    opts += ['<option value="l:%s">%s</option>' % (e(k), e(loc_name[k])) for k in paris]
    opts.append("</optgroup>")
    for dep in DEPS[1:]:
        ks = sorted([k for k in loc_pages if not k.startswith("paris-") and by_loc_dep(by_loc, k) == dep], key=lambda k: slugify(loc_name[k]))
        opts.append('<optgroup label="%s (%s)">' % (e(DEP_NAME[dep]), dep))
        opts.append('<option value="d:%s">Tout le %s</option>' % (dep, dep))
        opts += ['<option value="l:%s">%s</option>' % (e(k), e(loc_name[k])) for k in ks]
        opts.append("</optgroup>")

    order = sorted(cuisine_pages, key=lambda c: (CUISINES[c][3] != "classique", -len(by_cuisine[c])))
    hd = {
        "base": site.base,
        "cuisines": [{"k": c, "label": CUISINES[c][1], "page": cuisine_pages[c], "syn": SYNONYMS.get(c, [])} for c in order],
        "short": {c: v[1] for c, v in CUISINES.items()},
        "locs": loc_pages, "deps": {d: "halal/%s/" % DEP_SLUG[d] for d in DEPS},
        "cl": {"%s|%s" % k: p for k, p in cl_pages.items()},
        "sel": {k: p for k, p in sel_pages.items()},
    }

    # Tables à découvrir
    tables = sorted([it for it in items if is_table(it)], key=lambda it: (-table_score(it), it["name"].lower()))
    tables_html = "".join(table_card(site, it) for it in tables[:6])
    table_links = []
    for key in ("tables-gastronomiques", "a-table"):
        if key in sel_pages:
            label = next(x[1] for x in SELECTIONS if x[0] == key)
            table_links.append('<a class="lnk" href="%s">%s <small>%d</small></a>' % (e(site.href(sel_pages[key])), e(label), len(sel_items[key])))

    # Cuisines du monde / street food
    monde = [c for c in order if CUISINES[c][3] == "monde"]
    classiques_ordre = ["pizza", "kebab", "burger", "poulet", "tacos", "sandwich", "pates", "sushi", "grillades", "couscous",
                        "brunch", "crepes", "salades", "poisson", "desserts", "glaces", "salon_the"]
    street = [c for c in classiques_ordre if c in cuisine_pages]
    vedettes = ["francaise", "marocaine", "libanaise", "indienne", "turque", "algerienne", "italienne", "pakistanaise",
                "japonaise", "africaine", "chinoise", "tunisienne"]
    monde_tiles = [c for c in vedettes if c in cuisine_pages and c in photos][:8]
    monde_rest = [(CUISINES[c][1], site.href(cuisine_pages[c]), len(by_cuisine[c])) for c in monde if c not in monde_tiles]
    street_tiles = [c for c in street if c in photos][:8]
    street_rest = [(CUISINES[c][1], site.href(cuisine_pages[c]), len(by_cuisine[c])) for c in street if c not in street_tiles]

    examples = [c for c in ("marocaine", "libanaise", "indienne", "francaise", "turque", "couscous") if c in cuisine_pages][:5]
    ex_html = " · ".join('<a href="%s">%s</a>' % (e(site.href(cuisine_pages[c])), e(CUISINES[c][1])) for c in examples)
    if "tables-gastronomiques" in sel_pages:
        ex_html += ' · <a href="%s">Gastronomique</a>' % e(site.href(sel_pages["tables-gastronomiques"]))

    sel_cards = "".join(
        '<li><a class="sel" href="%s">%s<span><strong>%s</strong><small>%s</small></span></a></li>' % (
            e(site.href(sel_pages[k])), icon(ic), e(short), e(count_txt(len(sel_items[k]))))
        for k, short, _l, ic, _f in SELECTIONS if k in sel_pages and k not in ("tables-gastronomiques", "a-table"))

    paris_links = [(loc_name[k], site.href(loc_pages[k]), loc_count.get(k, 0)) for k in paris]
    top_villes = sorted([k for k in loc_pages if not k.startswith("paris-")], key=lambda k: -loc_count.get(k, 0))[:16]
    ville_links = [(loc_name[k], site.href(loc_pages[k]), loc_count.get(k, 0)) for k in sorted(top_villes, key=lambda k: slugify(loc_name[k]))]

    apk = ""
    try:
        with open(os.path.join(dist, "config.js"), encoding="utf-8") as f:
            m = re.search(r"apkUrl:\s*'(https://[^']+)'", f.read())
            apk = m.group(1) if m else ""
    except OSError:
        pass

    hero_imgs = ""
    if "hero" in photos:
        hero_imgs += img_tag(photos["hero"], 760, 860, "h-main", eager=True)
    if "hero2" in photos:
        hero_imgs += img_tag(photos["hero2"], 300, 300, "h-inset", eager=True)

    cheap, week = weekly_cheap(items)
    cheap_html = ordered_cards(site, [it for _c, it in cheap]) if cheap else ""
    ev_html = ""
    for ev in (events or {}).values():
        target = ("guides/%s/" % ev["guide"]) if ev.get("guide") else ""
        ev_html += ('<a class="event" href="%s" data-from="%s" data-to="%s" hidden><span class="kicker">%s</span>'
                    '<strong>%s</strong><span class="ev-go">Lire le guide</span></a>') % (
            e(site.href(target)), e(ev.get("from", "")), e(ev.get("to", "")), e(ev.get("label", "")), e(ev.get("text", "")))

    body = """{events}
<section class="hero">
  <div class="hero-text">
    <p class="eyebrow">Paris &amp; petite couronne</p>
    <h1>Les bonnes tables <em>halal</em> de Paris</h1>
    <p class="hero-lead">Tables gastronomiques, cuisines du monde et grands classiques : {n} adresses, avec horaires et une information halal claire. Mises à jour chaque semaine.</p>
    <form class="hsearch" id="hsearch" action="{base}carte/" role="search" autocomplete="off">
      <label class="hs-field hs-what"><span>Quoi ?</span><input id="hq" name="q" type="search" placeholder="Une cuisine, un plat, un restaurant…" aria-autocomplete="list" aria-controls="hsugg"></label>
      <label class="hs-field hs-where"><span>Où ?</span><select id="ho" aria-label="Où ?">{opts}</select></label>
      <button class="btn btn-primary hs-go" type="submit">{search_icon}<span>Rechercher</span></button>
      <ul class="hs-sugg" id="hsugg" role="listbox" hidden></ul>
    </form>
    <p class="hero-ex">Par exemple : {examples}</p>
  </div>
  <div class="hero-art" aria-hidden="true">{hero_imgs}</div>
</section>

<section class="h-sec" aria-labelledby="h-tables">
  <div class="h-head"><div><p class="kicker">À table</p><h2 id="h-tables">Tables à découvrir</h2></div>
    <div class="h-links">{table_links}</div></div>
  <p class="h-intro">Des restaurants où l’on prend le temps : cuisine française, grandes tables du monde, steakhouses. Chaque fiche précise d’où vient l’information halal.</p>
  <ul class="tcards">{tables}</ul>
</section>
{ad1}

<section class="h-sec" aria-labelledby="h-monde">
  <div class="h-head"><div><p class="kicker">Voyage</p><h2 id="h-monde">Cuisines du monde</h2></div><a class="lnk" href="{base}halal/">Toutes les cuisines</a></div>
  {monde_tiles}
  {monde_rest}
</section>

<section class="h-sec" id="ouverts" aria-labelledby="h-open">
  <div class="h-head"><div><p class="kicker"><span class="dot"></span> En ce moment</p><h2 id="h-open">Ouverts maintenant</h2></div>
    <button type="button" class="btn h-near" id="near">{locate_icon}<span>Autour de moi</span></button></div>
  <p class="h-sub" id="openCount">Chargement des horaires…</p>
  <ul class="cards" id="openList"></ul>
  <p><a class="lnk" href="{base}carte/?ouvert=1">Tous les restaurants ouverts sur la carte</a></p>
</section>

<section class="h-sec" aria-labelledby="h-cheap">
  <div class="h-head"><div><p class="kicker">Semaine {week}</p><h2 id="h-cheap">Petits prix de la semaine</h2></div></div>
  <p class="h-intro">Six adresses à petit budget, une par type de cuisine, renouvelées chaque lundi. Prix estimé : moins de 15 € par personne, à confirmer sur place.</p>
  {cheap}
</section>

<section class="h-sec" aria-labelledby="h-street">
  <div class="h-head"><div><p class="kicker">Les incontournables</p><h2 id="h-street">Les classiques</h2></div></div>
  {street_tiles}
  {street_rest}
</section>

<section class="h-sec" aria-labelledby="h-guides">
  <div class="h-head"><div><p class="kicker">À lire</p><h2 id="h-guides">Guides</h2></div><a class="lnk" href="{base}guides/">Tous les guides</a></div>
  {guides}
</section>

<section class="h-sec h-two" aria-labelledby="h-where">
  <div><p class="kicker">Par quartier</p><h2 id="h-where">Paris</h2>{paris}</div>
  <div><p class="kicker">&nbsp;</p><h2>Petite couronne</h2>{villes}<p><a class="lnk" href="{base}halal/">Toutes les villes</a></p></div>
</section>

<section class="h-sec" aria-labelledby="h-sel">
  <div class="h-head"><div><p class="kicker">Pratique</p><h2 id="h-sel">Sélections</h2></div></div>
  <ul class="sels">{sels}</ul>
</section>

<section class="h-sec halal-info" aria-labelledby="h-halal">
  <div class="h-head"><div><p class="kicker">Transparence</p><h2 id="h-halal">L’information halal, expliquée</h2></div></div>
  <ul class="hi-list">
    <li><span class="lvl lvl-certifie">Halal certifié</span><p>Un organisme de certification est indiqué pour ce restaurant. Son nom figure sur la fiche.</p></li>
    <li><span class="lvl lvl-declare">Halal signalé</span><p>Le restaurant se présente comme halal, ou des contributeurs l’ont signalé. Aucun certificat n’est connu : demandez sur place si c’est important pour vous.</p></li>
    <li><span class="lvl lvl-non_verifie">Halal à confirmer</span><p>L’information est incomplète. Vérifiez avant de commander.</p></li>
  </ul>
  <p class="h-intro">Quand un guide ou le restaurant lui-même indique le halal, la source est citée sur la fiche. Tayyib ne certifie rien : il rassemble et cite ce qui est publié.</p>
</section>

{ad2}
{don}
<section class="h-sec cta">
  <div><h2>Un restaurant manque ?</h2><p>Ajoutez-le sur OpenStreetMap ou signalez-le : il apparaîtra dans Tayyib au lundi suivant.</p></div>
  <div class="cta-btns">{apk}<a class="btn" href="{base}carte/">{map_icon}<span>Ouvrir la carte</span></a></div>
</section>
<script id="home-data" type="application/json">{hd}</script>""".format(
        events=ev_html, ad1=ad_slot(site), ad2=ad_slot(site), don=donate_box(site), week=week, cheap=cheap_html,
        guides=guide_cards(site, list(guides)[:3], photos),
        n=n, base=e(site.base), opts="".join(opts), search_icon=icon("search"), examples=ex_html, hero_imgs=hero_imgs,
        table_links="".join(table_links), tables=tables_html,
        monde_tiles=photo_tiles(site, monde_tiles, by_cuisine, cuisine_pages, photos, 300, 360, "t-monde"),
        monde_rest=('<div class="h-also"><span>Et aussi</span>%s</div>' % text_links(monde_rest)) if monde_rest else "",
        locate_icon=icon("locate"),
        street_tiles=photo_tiles(site, street_tiles, by_cuisine, cuisine_pages, photos, 260, 180, "t-street"),
        street_rest=('<div class="h-also"><span>Et aussi</span>%s</div>' % text_links(street_rest)) if street_rest else "",
        paris=text_links(paris_links), villes=text_links(ville_links), sels=sel_cards,
        apk=('<a class="btn btn-primary" href="%s">%s<span>Appli Android</span></a>' % (e(apk), icon("download"))) if apk else "",
        map_icon=icon("map"), hd=json.dumps(hd, ensure_ascii=False).replace("</", "<\\/"))

    credits = sorted({ph.get("author") for ph in photos.values() if ph.get("author") and ph.get("author") != "Pexels"})
    foot = '<p>Photos d’illustration : <a href="https://www.pexels.com" target="_blank" rel="noopener">Pexels</a>%s. Elles ne représentent pas les restaurants listés.</p>\n  ' % (
        (" (" + ", ".join(e(c) for c in credits) + ")") if credits else "")
    scripts = ('<script>if (/^#r-/.test(location.hash)) location.replace("%scarte/" + location.hash);</script>\n'
               '<script src="%shours.js"></script>\n<script src="%shome.js"></script>\n') % (site.base, e(site.base), e(site.base))
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "Tayyib", "url": site.abs(""),
           "description": "Restaurants halal à Paris et en petite couronne", "inLanguage": "fr-FR"}]
    return page(site, "", "Tayyib — Les bonnes tables halal de Paris et de la petite couronne",
                "Restaurants halal à Paris et en petite couronne : tables gastronomiques, cuisines du monde (marocaine, libanaise, "
                "indienne…) et classiques (pizza, kebab, burger, poulet frit). %d adresses avec horaires et information halal claire." % n,
                body, None, ld, wide=True, scripts=scripts, foot_extra=foot)


def by_loc_dep(by_loc, key):
    for (k, _n), its in by_loc.items():
        if k == key:
            return its[0]["dep"]
    return None


def load_guides():
    try:
        with open(os.path.join(ROOT, "data", "guides.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"guides": [], "events": {}}


def ordered_cards(site, its, extra=None):
    """Cartes dans l'ordre donné ; extra(it) ajoute un complément (distance, type de plat…)."""
    out = []
    for it in its:
        html_card = card(site, it)
        if extra:
            html_card = html_card.replace('<p class="card-meta">', '<p class="card-kicker">%s</p><p class="card-meta">' % e(extra(it)), 1)
        out.append(html_card)
    return '<ul class="cards">%s</ul>' % "".join(out)


def guide_page(site, g, ctx, items, by_id, by_cuisine, sel_items, sel_pages, photos):
    parts = []
    for b in g.get("blocks", []):
        t = b.get("type")
        if t == "p":
            parts.append('<p class="g-p">%s</p>' % e(b["text"]))
        elif t == "h2":
            parts.append('<h2 class="g-h2">%s</h2>' % e(b["text"]))
        elif t == "picks":
            its = [by_id[i] for i in b.get("ids", []) if i in by_id]
            if its:
                parts.append(ordered_cards(site, its))
        elif t == "near":
            here = {"lat": b["lat"], "lon": b["lon"]}
            near = [(it, km(here, it)) for it in items]
            near = [(it, d) for it, d in near if d <= b.get("km", 1.5)]
            near.sort(key=lambda x: (not is_table(x[0]), x[1]))
            near = near[:b.get("limit", 8)]
            if near:
                dist = {it["id"]: d for it, d in near}
                parts.append(ordered_cards(site, [it for it, _ in near], lambda it: (
                    "à %d m" % round(dist[it["id"]] * 1000, -1)) if dist[it["id"]] < 1 else ("à %.1f km" % dist[it["id"]]).replace(".", ",")))
            else:
                parts.append('<p class="g-p">Aucune adresse dans ce rayon pour le moment.</p>')
        elif t == "offers":
            parts.append('<ul class="offers">%s</ul>' % "".join(
                '<li><strong>%s</strong>%s<p>%s</p><a href="%s" target="_blank" rel="noopener">Source : %s</a></li>' % (
                    e(o["name"]), ('<span>%s</span>' % e(o["where"])) if o.get("where") else "", e(o["text"]),
                    e(o["src"]), e(o.get("srcName") or "source")) for o in b.get("items", [])))
        elif t == "selection":
            key = b.get("key")
            its = sorted(sel_items.get(key, []), key=lambda it: (-table_score(it), it["name"].lower()))[:b.get("limit", 9)]
            if its:
                parts.append(ordered_cards(site, its))
                if key in sel_pages:
                    parts.append('<p><a class="lnk" href="%s">Voir toute la sélection</a></p>' % e(site.href(sel_pages[key])))
        elif t == "cuisines":
            links = [(CUISINES[c][1], site.href(ctx["cuisine_pages"][c]), len(by_cuisine[c])) for c in b.get("keys", [])
                     if c in ctx["cuisine_pages"]]
            if links:
                parts.append(text_links(links))
    srcs = g.get("sources") or []
    if srcs:
        parts.append('<section class="g-src"><h2 class="g-h2">Sources</h2><ul>%s</ul></section>' % "".join(
            '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (e(x["url"]), e(x["name"])) for x in srcs))
    ph = photos.get(g.get("photo"))
    body = ('<article class="guide"><header class="g-head"><p class="kicker">%s</p><h1>%s</h1><p class="p-lead">%s</p>'
            '<p class="g-date">Mis à jour le %s</p></header>%s<div class="g-body">%s</div></article>') % (
        e(g.get("kicker", "Guide")), e(g["title"]), e(g.get("lead", "")), e(fr_date(g.get("updated", "") + "T00:00:00+00:00")),
        img_tag(ph, 1100, 520, "g-photo", eager=True) if ph else "", "".join(parts))
    path = "guides/%s/" % g["slug"]
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g.get("lead", ""),
          "dateModified": g.get("updated"), "inLanguage": "fr-FR", "mainEntityOfPage": site.abs(path),
          "publisher": {"@type": "Organization", "name": "Tayyib", "url": site.abs("")}}
    return path, page(site, path, "%s | Tayyib" % g["title"], g.get("lead", ""), body,
                      [("Tayyib", ""), ("Guides", "guides/"), (g["title"], path)], [ld])


def guide_cards(site, guides, photos):
    return '<ul class="gcards">%s</ul>' % "".join(
        '<li><a class="gcard" href="%s">%s<span class="gc-txt"><span class="tc-kicker">%s</span><strong>%s</strong><span>%s</span></span></a></li>' % (
            e(site.href("guides/%s/" % g["slug"])), img_tag(photos[g["photo"]], 420, 260, "gc-img") if g.get("photo") in photos else "",
            e(g.get("kicker", "Guide")), e(g["title"]), e(g.get("lead", ""))) for g in guides)


def weekly_cheap(items, n=6, today=None):
    """Petits prix de la semaine : une adresse par type de cuisine, tirage différent chaque semaine."""
    today = today or dt.date.today()
    year, week, _ = today.isocalendar()
    rnd = random.Random(year * 100 + week)
    pool = [it for it in items if it.get("price") == "lt15" and it.get("addr") and it.get("_week")]
    by_type = defaultdict(list)
    for it in pool:
        for c in it["cuisines"]:
            if c in CUISINES and CUISINES[c][0]:
                by_type[c].append(it)
    types = sorted(by_type)
    rnd.shuffle(types)
    picks, used = [], set()
    for c in types:
        cands = sorted([x for x in by_type[c] if x["id"] not in used], key=lambda x: x["id"])
        if cands:
            x = rnd.choice(cands)
            picks.append((c, x))
            used.add(x["id"])
        if len(picks) == n:
            break
    return picks, week


def proposer_page(site):
    mail = site.contact
    body = """<header class="p-head"><p class="kicker">Participer</p><h1>Proposer un restaurant</h1>
<p class="p-lead">Un restaurant halal manque, une fiche est fausse, vous êtes restaurateur et voulez compléter la vôtre (carte, photos, certification) ? Dites-le-nous : chaque proposition est vérifiée avant publication.</p></header>
<form class="propose" id="propose">
  <label>Nom du restaurant<input name="nom" required></label>
  <label>Adresse<input name="adresse" required placeholder="Numéro, rue, code postal, ville"></label>
  <label>Type de cuisine ou plats<input name="cuisine" placeholder="Ex. : marocaine, pizza, poulet frit…"></label>
  <label>Information halal<select name="halal"><option>Certifié (organisme connu)</option><option>Annoncé halal par le restaurant</option><option>Je ne sais pas</option></select></label>
  <label>Organisme de certification, site web ou lien Instagram<input name="lien" placeholder="Facultatif"></label>
  <label>Votre message<textarea name="message" rows="4" placeholder="Erreur à corriger, horaires, spécialités, menu…"></textarea></label>
  <label>Vous êtes<select name="qui"><option>Client</option><option>Restaurateur</option></select></label>
  <button class="btn btn-primary" type="submit">Envoyer la proposition</button>
  <p class="hint" id="proposeMsg"></p>
</form>
<section class="p-sec"><h2>Autre possibilité : OpenStreetMap</h2><p>Tayyib se met à jour chaque lundi à partir d’OpenStreetMap, la carte collaborative. Un restaurant ajouté ou corrigé là-bas, avec la mention halal (diet:halal=yes), apparaît ici la semaine suivante.</p>
<p><a class="lnk" href="https://www.openstreetmap.org/" target="_blank" rel="noopener">Ouvrir OpenStreetMap</a></p></section>
<script>
(function () {{
  var f = document.getElementById('propose'), msg = document.getElementById('proposeMsg');
  var FORM = {form}, MAIL = {mail};
  f.addEventListener('submit', function (ev) {{
    ev.preventDefault();
    var d = new FormData(f), lines = [];
    d.forEach(function (v, k) {{ lines.push(k + ' : ' + v); }});
    if (FORM) {{ window.open(FORM, '_blank', 'noopener'); msg.textContent = 'Le formulaire s’ouvre dans un nouvel onglet.'; return; }}
    if (MAIL) {{ location.href = 'mailto:' + MAIL + '?subject=' + encodeURIComponent('Tayyib : ' + (d.get('nom') || 'proposition')) + '&body=' + encodeURIComponent(lines.join('\\n')); return; }}
    msg.textContent = 'L’envoi en ligne arrive bientôt. En attendant, ajoutez le restaurant sur OpenStreetMap (lien ci-dessous).';
  }});
}})();
</script>""".format(form=json.dumps(site.form), mail=json.dumps(mail))
    return page(site, "proposer/", "Proposer un restaurant halal | Tayyib",
                "Ajoutez un restaurant halal à Tayyib ou signalez une erreur. Restaurateurs : complétez votre fiche.",
                body, [("Tayyib", ""), ("Proposer un restaurant", "proposer/")])


def list_ld(site, items):
    return {"@context": "https://schema.org", "@type": "ItemList", "numberOfItems": len(items),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": site.abs(it["_page"]), "name": it["name"]}
                                for i, it in enumerate(sorted(items, key=lambda x: x["name"].lower()))]}


# ---------------------------------------------------------------- assemblage

def build(dist, site_url, geo_enabled, budget, cache_path, verification):
    data_path = os.path.join(dist, "data", "restaurants.json")
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    items = data.get("items") or []
    donate = ""
    try:
        with open(os.path.join(dist, "config.js"), encoding="utf-8") as f:
            m = re.search(r"paypalDonateUrl:\s*'([^']*)'", f.read())
            donate = m.group(1) if m and m.group(1).startswith("http") else ""
    except OSError:
        pass
    site = Site(site_url, fr_date(data.get("updated", "")), verification, donate)
    try:
        with open(os.path.join(dist, "config.js"), encoding="utf-8") as f:
            cfg = f.read()
        grab = lambda k: (re.search(r"%s:\s*'([^']*)'" % k, cfg) or [None, ""])[1]
        site.ads_client = grab("adsenseClient") if grab("adsenseClient").startswith("ca-pub-") else ""
        site.ads_slot = grab("listSlot")
        site.contact = grab("contactEmail") if "@" in grab("contactEmail") else ""
        site.form = grab("suggestFormUrl") if grab("suggestFormUrl").startswith("http") else ""
    except OSError:
        pass

    geo = geocode(items, cache_path, geo_enabled, budget)
    weeks = load_weeks(data_path)
    for it in items:
        it["_geo"] = geo.get(it["id"])
        it["_loc"] = locality_of(it, geo)
        it["_week"] = weeks.get(it["id"])
        it["_index"] = bool(it.get("addr") or it.get("oh") or it.get("phone") or it.get("website"))

    # Enseignes présentes plusieurs fois au même endroit : l'adresse distingue les titres
    same = Counter((it["name"].lower(), it["_loc"][0] if it["_loc"] else it["dep"]) for it in items)
    for it in items:
        it["_dup"] = same[(it["name"].lower(), it["_loc"][0] if it["_loc"] else it["dep"])] > 1

    # Adresses des fiches : nom + lieu, stables d'une semaine à l'autre
    taken = set()
    for it in sorted(items, key=lambda x: x["id"]):
        where = it["_loc"][0] if it["_loc"] else DEP_SLUG[it["dep"]]
        base = "%s-%s" % (slugify(it["name"]), where)
        slug = base if base not in taken else "%s-%s" % (base, slugify(it["id"]))
        taken.add(slug)
        it["_page"] = "restaurant/%s/" % slug

    by_loc = defaultdict(list)
    for it in items:
        if it["_loc"]:
            by_loc[it["_loc"]].append(it)
    by_dep = defaultdict(list)
    for it in items:
        by_dep[it["dep"]].append(it)
    by_cuisine = defaultdict(list)
    for it in items:
        for c in it["cuisines"]:
            if c in CUISINES and CUISINES[c][0]:
                by_cuisine[c].append(it)

    loc_pages = {key: "halal/%s/" % key for (key, _name), its in by_loc.items() if len(its) >= MIN_LOCALITY}
    loc_name = {key: name for (key, name) in by_loc}
    cuisine_pages = {c: "halal/%s/" % CUISINES[c][0] for c in by_cuisine}
    cl_items = defaultdict(list)
    for (key, _name), its in by_loc.items():
        if key not in loc_pages:
            continue
        for it in its:
            for c in it["cuisines"]:
                if c in cuisine_pages:
                    cl_items[(key, c)].append(it)
    cl_pages = {k: "halal/%s/%s/" % (k[0], CUISINES[k[1]][0]) for k, its in cl_items.items() if len(its) >= MIN_CUISINE_LOCALITY}
    reserved = set(DEP_SLUG.values()) | {CUISINES[c][0] for c in cuisine_pages}
    clash = reserved & set(loc_pages)
    for k in clash:  # une commune qui porterait le nom d'une cuisine : on lui ajoute « -ville »
        loc_pages[k] = "halal/%s-ville/" % k
    ctx = {"loc_pages": loc_pages, "cuisine_pages": cuisine_pages, "cl_pages": cl_pages}
    sel_items = {s[0]: [it for it in items if s[4](it)] for s in SELECTIONS}
    sel_pages = {k: "selection/%s/" % k for k, its in sel_items.items() if len(its) >= MIN_SELECTION}
    try:
        with open(os.path.join(ROOT, "data", "photos.json"), encoding="utf-8") as f:
            photos = json.load(f).get("photos", {})
    except (OSError, ValueError):
        photos = {}

    files = {}
    sitemap = [("", True)]

    # Fiches restaurant
    for it in items:
        nearby = sorted(((o, km(it, o)) for o in items if o is not it), key=lambda x: x[1])
        nearby = [(o, d) for o, d in nearby[:6] if d <= NEARBY_KM]
        files[it["_page"]] = restaurant_page(site, it, nearby, ctx)
        sitemap.append((it["_page"], it["_index"]))

    def loc_links(dep, exclude=None):
        out = []
        for (key, name), its in sorted(by_loc.items(), key=lambda x: paris_sort(x[0][0])):
            if key in loc_pages and its[0]["dep"] == dep and key != exclude:
                out.append((name, site.href(loc_pages[key]), len(its)))
        return out

    # Villes et arrondissements
    for (key, name), its in by_loc.items():
        if key not in loc_pages:
            continue
        dep = its[0]["dep"]
        path = loc_pages[key]
        chips = [(CUISINES[c][2].replace(" halal", ""), site.href(cl_pages[(key, c)]), len(cl_items[(key, c)]))
                 for c in sorted(cuisine_pages, key=lambda c: -len(cl_items.get((key, c), []))) if (key, c) in cl_pages]
        body = ('<header class="p-head"><h1>Restaurants halal %s</h1><p class="p-lead">%s signalés halal %s%s. '
                'Adresse, horaires, services et information halal pour chaque adresse.</p></header>%s'
                '<section class="p-sec">%s</section>'
                '<section class="p-sec"><h2>Autres villes %s</h2>%s</section>') % (
            e(a_loc(name)), e(count_txt(len(its))), e(a_loc(name)),
            e(", surtout " + top_cuisines_txt(its)) if top_cuisines_txt(its) else "",
            ('<nav class="p-sec" aria-label="Par cuisine"><h2>Par type de cuisine</h2>%s</nav>' % link_grid(chips)) if chips else "",
            cards(site, its), e(DEP_OF[dep]) if dep != "75" else "de Paris (arrondissements)",
            link_grid(loc_links(dep, key)))
        title = "Restaurants halal %s : %s | Tayyib" % (a_loc(name), count_txt(len(its)))
        desc = "%s halal %s : %s. Horaires, adresse, terrasse, vente à emporter." % (
            count_txt(len(its)).capitalize(), a_loc(name), top_cuisines_txt(its, 3) or "toutes cuisines")
        crumbs = [("Tayyib", ""), (DEP_NAME[dep], "halal/%s/" % DEP_SLUG[dep]), (name, path)]
        files[path] = page(site, path, title, desc, body, crumbs, [list_ld(site, its)])
        sitemap.append((path, True))

    # Cuisine dans une ville
    for (key, c), path in cl_pages.items():
        its = cl_items[(key, c)]
        name = loc_name[key]
        dep = its[0]["dep"]
        label = CUISINES[c][2]
        others = [(CUISINES[o][2].replace(" halal", ""), site.href(p), len(cl_items[(k, o)]))
                  for (k, o), p in sorted(cl_pages.items(), key=lambda x: x[1]) if k == key and o != c]
        body = ('<header class="p-head"><h1>%s %s</h1><p class="p-lead">%s %s.</p></header>'
                '<section class="p-sec">%s</section>'
                '<section class="p-sec"><h2>Voir aussi</h2><ul class="p-more"><li><a href="%s">Tous les restaurants halal %s</a></li>'
                '<li><a href="%s">%s à Paris et en petite couronne</a></li></ul>%s</section>') % (
            e(label), e(a_loc(name)), e(count_txt(len(its))), e(a_loc(name)), cards(site, its),
            e(site.href(loc_pages[key])), e(a_loc(name)), e(site.href(cuisine_pages[c])), e(label),
            ('<h3>Autres cuisines %s</h3>%s' % (e(a_loc(name)), link_grid(others))) if others else "")
        title = "%s %s (%d adresses) | Tayyib" % (label, a_loc(name), len(its))
        desc = "%s %s : %s avec adresse, horaires, terrasse et vente à emporter." % (label, a_loc(name), count_txt(len(its)))
        crumbs = [("Tayyib", ""), (DEP_NAME[dep], "halal/%s/" % DEP_SLUG[dep]), (name, loc_pages[key]),
                  (CUISINES[c][1], path)]
        files[path] = page(site, path, title, desc, body, crumbs, [list_ld(site, its)])
        sitemap.append((path, True))

    # Cuisines (toute la zone)
    for c, path in cuisine_pages.items():
        its = by_cuisine[c]
        label = CUISINES[c][2]
        sections = []
        for dep in DEPS:
            sub = [it for it in its if it["dep"] == dep]
            if sub:
                sections.append('<section class="p-sec"><h2>%s %s <small>%d</small></h2>%s</section>' % (
                    e(label), e(DEP_IN[dep]), len(sub), cards(site, sub)))
        in_locs = [("%s" % loc_name[k], site.href(p), len(cl_items[(k, cc)])) for (k, cc), p in sorted(cl_pages.items()) if cc == c]
        body = ('<header class="p-head"><h1>%s à Paris et en petite couronne</h1><p class="p-lead">%s dans Paris, '
                'les Hauts-de-Seine, la Seine-Saint-Denis et le Val-de-Marne.</p></header>%s%s') % (
            e(label), e(count_txt(len(its))),
            ('<nav class="p-sec" aria-label="Par ville"><h2>Par ville</h2>%s</nav>' % link_grid(in_locs)) if in_locs else "",
            "".join(sections))
        title = "%s à Paris et en petite couronne (%d adresses) | Tayyib" % (label, len(its))
        desc = "%s à Paris, dans le 92, le 93 et le 94 : %s avec adresse, horaires et information halal." % (label, count_txt(len(its)))
        files[path] = page(site, path, title, desc, body, [("Tayyib", ""), ("Cuisines", "halal/"), (CUISINES[c][1], path)],
                           [list_ld(site, its)])
        sitemap.append((path, True))

    # Sélections (ouverts tard, 100 % halal, terrasse…)
    for key, short, label, _icon, _f in SELECTIONS:
        if key not in sel_pages:
            continue
        path, its = sel_pages[key], sel_items[key]
        sections = []
        for dep in DEPS:
            sub_its = [it for it in its if it["dep"] == dep]
            if sub_its:
                sections.append('<section class="p-sec"><h2>%s <small>%d</small></h2>%s</section>' % (
                    e(DEP_NAME[dep]), len(sub_its), cards(site, sub_its)))
        others = [(s[1], site.href(sel_pages[s[0]]), len(sel_items[s[0]])) for s in SELECTIONS if s[0] in sel_pages and s[0] != key]
        body = ('<header class="p-head"><h1>%s à Paris et en petite couronne</h1><p class="p-lead">%s, d’après les informations '
                'OpenStreetMap mises à jour chaque semaine. Pensez à vérifier avant de vous déplacer.</p></header>%s'
                '<nav class="p-sec" aria-label="Autres sélections"><h2>Autres sélections</h2>%s</nav>') % (
            e(label), e(count_txt(len(its))), "".join(sections), link_grid(others))
        files[path] = page(site, path, "%s à Paris et en petite couronne (%d) | Tayyib" % (label, len(its)),
                           "%s à Paris et en petite couronne : %s avec adresse, horaires et information halal." % (label, count_txt(len(its))),
                           body, [("Tayyib", ""), ("Sélections", "halal/"), (short, path)], [list_ld(site, its)])
        sitemap.append((path, True))

    # Départements
    for dep in DEPS:
        its = by_dep.get(dep, [])
        path = "halal/%s/" % DEP_SLUG[dep]
        groups = defaultdict(list)
        for it in its:
            k = it["_loc"] if it["_loc"] and it["_loc"][0] in loc_pages else None
            groups[k].append(it)
        secs = []
        for k in sorted(groups, key=lambda x: (x is None, paris_sort(x[0]) if x else "")):
            sub = groups[k]
            head = ('<a href="%s">%s</a>' % (e(site.href(loc_pages[k[0]])), e(k[1]))) if k else (
                "Autres adresses %s" % e(DEP_OF[dep]) if dep != "75" else "Arrondissement non précisé")
            secs.append('<section class="p-sec"><h2>%s <small>%d</small></h2>%s</section>' % (head, len(sub), cards(site, sub)))
        body = ('<header class="p-head"><h1>Restaurants halal %s</h1><p class="p-lead">%s signalés halal %s%s.</p></header>'
                '<nav class="p-sec" aria-label="Par %s"><h2>Par %s</h2>%s</nav>%s') % (
            e(DEP_IN[dep]), e(count_txt(len(its))), e(DEP_IN[dep]),
            e(", surtout " + top_cuisines_txt(its)) if top_cuisines_txt(its) else "",
            "arrondissement" if dep == "75" else "ville", "arrondissement" if dep == "75" else "ville",
            link_grid(loc_links(dep)), "".join(secs))
        title = "Restaurants halal %s (%s) : %s | Tayyib" % (DEP_IN[dep], dep, count_txt(len(its)))
        desc = "%s halal %s (%s) : %s. Carte, horaires, terrasse, vente à emporter." % (
            count_txt(len(its)).capitalize(), DEP_IN[dep], dep, top_cuisines_txt(its, 3) or "toutes cuisines")
        files[path] = page(site, path, title, desc, body, [("Tayyib", ""), (DEP_NAME[dep], path)], [list_ld(site, its)])
        sitemap.append((path, True))

    # Sommaire
    dep_secs = "".join(
        '<section class="p-sec"><h2><a href="%s">%s</a> <small>%d</small></h2>%s</section>' % (
            e(site.href("halal/%s/" % DEP_SLUG[d])), e("%s (%s)" % (DEP_NAME[d], d)), len(by_dep.get(d, [])), link_grid(loc_links(d)))
        for d in DEPS)
    cuis = [(CUISINES[c][2], site.href(p), len(by_cuisine[c])) for c, p in sorted(cuisine_pages.items(), key=lambda x: -len(by_cuisine[x[0]]))]
    body = ('<header class="p-head"><h1>Restaurants halal à Paris et en petite couronne</h1><p class="p-lead">%s signalés halal '
            'dans Paris, les Hauts-de-Seine, la Seine-Saint-Denis et le Val-de-Marne, par ville et par type de cuisine.</p></header>'
            '<nav class="p-sec" aria-label="Par cuisine"><h2>Par type de cuisine</h2>%s</nav>'
            '<nav class="p-sec" id="selections" aria-label="Sélections"><h2>Sélections</h2>%s</nav>%s') % (
        e(count_txt(len(items))), link_grid(cuis),
        link_grid([(s[1], site.href(sel_pages[s[0]]), len(sel_items[s[0]])) for s in SELECTIONS if s[0] in sel_pages]), dep_secs)
    files["halal/"] = page(site, "halal/", "Restaurants halal à Paris et en petite couronne, par ville et par cuisine | Tayyib",
                           "%s halal à Paris (75), dans le 92, le 93 et le 94, classés par ville, arrondissement et type de cuisine."
                           % count_txt(len(items)).capitalize(), body, [("Tayyib", ""), ("Villes et cuisines", "halal/")])
    sitemap.append(("halal/", True))

    # Carte : l'appli passe de l'accueil à /carte/ (l'APK, lui, garde l'appli en page d'accueil)
    with open(os.path.join(dist, "index.html"), encoding="utf-8") as f:
        app_html = f.read()
    files["carte/"] = carte_page(site, app_html)
    sitemap.append(("carte/", True))
    try:
        man_path = os.path.join(dist, "manifest.webmanifest")
        with open(man_path, encoding="utf-8") as f:
            man = json.load(f)
        man["start_url"] = "carte/"
        with open(man_path, "w", encoding="utf-8") as f:
            json.dump(man, f, ensure_ascii=False, indent=2)
    except (OSError, ValueError):
        pass

    # Guides
    gdata = load_guides()
    by_id = {it["id"]: it for it in items}
    guides = gdata.get("guides", [])
    for g in guides:
        gpath, ghtml = guide_page(site, g, ctx, items, by_id, by_cuisine, sel_items, sel_pages, photos)
        files[gpath] = ghtml
        sitemap.append((gpath, True))
    files["guides/"] = page(site, "guides/", "Guides : où manger halal à Paris | Tayyib",
                            "Nos guides pour manger halal à Paris : couscous, quartiers touristiques, ramadan…",
                            '<header class="p-head"><p class="kicker">Guides</p><h1>Où manger halal à Paris</h1><p class="p-lead">'
                            'Des sélections par plat, par quartier et par occasion, avec la source de chaque information halal.</p></header>%s'
                            % guide_cards(site, guides, photos), [("Tayyib", ""), ("Guides", "guides/")])
    sitemap.append(("guides/", True))

    # Proposer un restaurant
    files["proposer/"] = proposer_page(site)
    sitemap.append(("proposer/", True))

    # Page d'accueil
    files[""] = home_page(site, items, ctx, by_cuisine, by_loc, loc_name, sel_pages, sel_items, photos, dist,
                          guides, gdata.get("events", {}))

    # Page introuvable (fiche retirée de la liste, adresse mal tapée)
    files["404.html"] = page(site, "404.html", "Page introuvable | Tayyib", "Cette page n’existe pas ou plus.",
                             '<header class="p-head"><h1>Page introuvable</h1><p class="p-lead">Ce restaurant n’est peut-être plus '
                             'dans la liste, ou l’adresse a changé.</p></header><div class="d-actions">'
                             '<a class="act act-primary" href="%scarte/">%s<span>Ouvrir la carte</span></a>'
                             '<a class="act" href="%shalal/">Parcourir par ville</a></div>' % (e(site.base), icon("map"), e(site.base)),
                             index=False)

    # Écriture
    for rel, content in files.items():
        out = os.path.join(dist, rel, "index.html") if (rel == "" or rel.endswith("/")) else os.path.join(dist, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(content)

    lastmod = (data.get("updated") or dt.datetime.now(dt.timezone.utc).isoformat())[:10]
    with open(os.path.join(dist, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for rel, ok in sitemap:
            if ok:
                f.write("  <url><loc>%s</loc><lastmod>%s</lastmod></url>\n" % (html.escape(site.abs(rel)), lastmod))
        f.write("</urlset>\n")
    with open(os.path.join(dist, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: %s\n" % site.abs("sitemap.xml"))

    # Validation Google Search Console sur la page d'accueil aussi
    if verification:
        home = os.path.join(dist, "index.html")
        with open(home, encoding="utf-8") as f:
            s = f.read()
        if "google-site-verification" not in s:
            s = s.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="google-site-verification" content="%s">'
                          % e(verification), 1)
            with open(home, "w", encoding="utf-8") as f:
                f.write(s)

    # L'appli partage l'adresse de la fiche plutôt que #r-…
    for it in items:
        page_path = it["_page"]
        loc_label = it["_loc"][1] if it["_loc"] else DEP_NAME[it["dep"]]
        for k in [k for k in it if k.startswith("_")]:
            del it[k]
        it["page"] = page_path
        it["loc"] = loc_label
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))

    n_index = sum(1 for _, ok in sitemap if ok)
    print("Pages SEO : %d fiches, %d villes, %d cuisines, %d cuisine×ville, %d dans le plan du site (%s)" % (
        len(items), len(loc_pages), len(cuisine_pages), len(cl_pages), n_index, site.url))
    return files


def paris_sort(key):
    m = re.fullmatch(r"paris-(\d+)(?:er|e)", key or "")
    return "0%02d" % int(m.group(1)) if m else "1" + (key or "")


def site_url_from(dist):
    if os.environ.get("SITE_URL"):
        return os.environ["SITE_URL"]
    try:
        with open(os.path.join(dist, "config.js"), encoding="utf-8") as f:
            m = re.search(r"siteUrl:\s*'(https?://[^']+)'", f.read())
            if m:
                return m.group(1)
    except OSError:
        pass
    return "https://example.github.io/tayyib/"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dist", default="dist")
    ap.add_argument("--site", help="adresse publique (par défaut : celle écrite dans dist/config.js)")
    ap.add_argument("--no-geocode", action="store_true", help="n'interroge pas les services de géocodage")
    ap.add_argument("--budget", type=int, default=800, help="nombre maximal de lieux à géocoder")
    ap.add_argument("--cache", default=os.path.join(ROOT, "data", "geo_cache.json"))
    a = ap.parse_args()
    build(a.dist, a.site or site_url_from(a.dist), not a.no_geocode, a.budget, a.cache,
          os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip())


if __name__ == "__main__":
    main()
