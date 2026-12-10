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
import shutil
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import halal_rules  # noqa: E402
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
# Transparence halal (voir data/overrides.json et la page /transparence/)
# Statuts halal : une seule source, data/halal-rules.json (lue aussi par www/halal.js)
LEVELS = halal_rules.LEVELS
VERIFIED = halal_rules.VERIFIED
LEVEL = halal_rules.SHORT
LEVEL_LONG = halal_rules.LONG
LEVEL_HELP = halal_rules.HELP
# Nature de chaque information : vérifiée par Tayyib, déclarée par le restaurateur, communautaire
BY = halal_rules.BY
ALL_HALAL = {"verifie": "Tout halal · vérifié", "declare": "Tout halal · déclaré"}
FAMILY = [("chaiseHaute", "Chaises hautes"), ("menuEnfant", "Menu enfant"), ("poussette", "Accès poussette"),
          ("tableLanger", "Table à langer"), ("jeux", "Espace de jeux"), ("grandesTables", "Grandes tables"),
          ("parking", "Parking à proximité"), ("groupes", "Réservation de groupe"), ("pmr", "Accessibilité PMR"),
          ("calme", "Niveau sonore")]
FAMILY_VALUES = {"calme": "Calme", "modere": "Modéré", "anime": "Animé", "partiel": "Partiel"}
OFFER_TYPES = {"iftar": "Menu iftar", "suhoor": "Suhoor", "buffet": "Buffet", "promo": "Promotion", "menu": "Menu spécial",
               "evenement": "Événement"}


def fval(x):
    """Champ simple ou {"v": valeur, "src": lien, "by": qui, "date": AAAA-MM-JJ}."""
    return x.get("v") if isinstance(x, dict) else x


def fmeta(x, by=None, src=None, date=None):
    if isinstance(x, dict):
        return x.get("by") or by, x.get("src") or src, x.get("date") or date
    return by, src, date


def family_of(it):
    fam = dict(it.get("family") or {})
    if "pmr" not in fam and it.get("wheelchair") in ("yes", "no", "limited"):
        fam["pmr"] = {"v": {"yes": True, "no": False, "limited": "partiel"}[it["wheelchair"]], "by": "osm"}
    return fam


def family_ok(it):
    fam = family_of(it)
    return any(fval(fam.get(k)) is True for k in ("chaiseHaute", "menuEnfant", "jeux", "tableLanger", "poussette"))


PRICE_BY = ("tayyib", "restaurateur")


def menu_ok(it):
    """Prix de la carte : affichés seulement si le relevé est daté et sourcé."""
    return bool(it.get("menuDate") and (it.get("menuSrc") or it.get("menuBy") in PRICE_BY))


def price_info(it):
    """(texte, vérifié ?, date) : prix vérifiés (prixMoyen, carte) d'abord, fourchette estimée sinon."""
    pm = it.get("prixMoyen")
    by_, src_, date = fmeta(pm) if pm is not None else (None, None, None)
    # Prix moyen affiché seulement s'il est daté et sourcé (lien/document, ou relevé Tayyib / restaurateur)
    if pm is not None and isinstance(fval(pm), (int, float)) and date and (src_ or by_ in PRICE_BY):
        return "Environ %s € par personne" % fmt_eur(fval(pm)), True, date
    prices = [d["price"] for d in it.get("dishes") or [] if isinstance(d.get("price"), (int, float))] if menu_ok(it) else []
    if prices:
        lo, hi = min(prices), max(prices)
        txt = ("Plats à %s €" % fmt_eur(lo)) if lo == hi else ("Plats de %s à %s €" % (fmt_eur(lo), fmt_eur(hi)))
        if it.get("menuScope"):
            txt = ("Prix relevé : %s €" % fmt_eur(lo)) if lo == hi else ("Prix relevés : %s à %s €" % (fmt_eur(lo), fmt_eur(hi)))
        return txt, True, it.get("menuDate")
    if it.get("price") in PRICE:
        return "%s par personne%s" % (PRICE[it["price"]], " (estimé)" if it.get("priceEst") else ""), False, None
    return None, False, None


def fmt_eur(v):
    return ("%d" % v) if float(v).is_integer() else ("%.2f" % v).replace(".", ",")


def short_date(iso):
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
    except ValueError:
        return str(iso)
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)
KINDS = {"boucherie": ("boucheries", "Boucheries halal", "boucherie"),
         "boulangerie": ("boulangeries", "Boulangeries et pâtisseries halal", "boulangerie"),
         "traiteur": ("traiteurs", "Traiteurs halal", "traiteur")}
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


SEL_INTRO = {
    "100-halal": "« Tout halal » n’est jamais une garantie : chaque adresse est classée selon la nature de l’information. "
                 "Seule la première catégorie a été vérifiée sur pièces par Tayyib.",
    "en-famille": "Au moins un équipement pour les familles est renseigné. Un seul équipement ne rend pas un lieu adapté à toutes les familles : "
                  "vérifiez ceux dont vous avez besoin, listés sur chaque adresse.",
}
SELECTIONS = [
    ("tables-gastronomiques", "Tables gastronomiques", "Tables halal gastronomiques", "star", lambda it: bool(it.get("gastro"))),
    ("a-table", "Restaurants à table", "Restaurants halal où l’on mange à table", "map", lambda it: it.get("type") == "restaurant"),
    ("ouverts-tard", "Ouverts après minuit", "Restaurants halal ouverts après minuit", "clock", _late),
    ("100-halal", "Tout halal", "Restaurants annoncés entièrement halal", "star", lambda it: halal_rules.all_halal(it) is not None),
    ("dimanche", "Ouverts le dimanche", "Restaurants halal ouverts le dimanche", "clock",
     lambda it: bool(it.get("_week")) and bool(it["_week"][6])),
    ("terrasse", "Avec terrasse", "Restaurants halal avec terrasse", "sun", lambda it: it.get("terrace") is True),
    ("livraison", "Livraison", "Restaurants halal qui livrent", "route", lambda it: it.get("delivery") is True),
    ("en-famille", "Équipements familles", "Restaurants halal avec des équipements pour les familles", "family", family_ok),
]
MIN_SELECTION = 3


# Photos d'illustration : copiées dans le site (dist/photos/) au moment de la génération, jamais chargées depuis
# Pexels par le navigateur (l'adresse IP des visiteurs ne part pas chez un tiers). Cache local : .cache/photos/.
# Sans réseau à la génération et sans cache, la photo est simplement omise.
PHOTOS = {"dist": None, "base": "/", "cache": os.path.join(ROOT, ".cache", "photos"), "fetch": True, "missing": set()}


def pexels_url(pid, w, h):
    return "https://images.pexels.com/photos/%d/pexels-photo-%d.jpeg?auto=compress&cs=tinysrgb&fit=crop&w=%d&h=%d" % (pid, pid, w, h)


def local_photo(pid, w, h):
    name = "%d-%dx%d.jpg" % (pid, w, h)
    cached = os.path.join(PHOTOS["cache"], name)
    if not os.path.exists(cached) and PHOTOS["fetch"] and name not in PHOTOS["missing"]:
        try:
            req = urllib.request.Request(pexels_url(pid, w, h), headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as r:
                body = r.read()
            if body[:3] != b"\xff\xd8\xff" or len(body) < 1024:
                raise ValueError("pas une image JPEG")
            os.makedirs(PHOTOS["cache"], exist_ok=True)
            with open(cached, "wb") as f:
                f.write(body)
        except Exception as ex:  # noqa: BLE001
            PHOTOS["missing"].add(name)
            print("::warning::Photo %s non téléchargée (%s) : omise" % (name, ex), file=sys.stderr)
    if not os.path.exists(cached) or not PHOTOS["dist"]:
        return None
    out = os.path.join(PHOTOS["dist"], "photos", name)
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copyfile(cached, out)
    return PHOTOS["base"] + "photos/" + name


def photo(ph, w, h):
    """Adresse locale d'une photo recadrée et de sa version haute densité (None si indisponible)."""
    return local_photo(ph["id"], w, h), local_photo(ph["id"], w * 2, h * 2)


def img_tag(ph, w, h, cls="", eager=False):
    src, src2 = photo(ph, w, h)
    if not src:
        return ""
    return '<img class="%s" src="%s"%s width="%d" height="%d" alt="%s" %s decoding="async">' % (
        cls, e(src), (' srcset="%s 2x"' % e(src2)) if src2 else "", w, h, e(ph.get("alt", "")), 'fetchpriority="high"' if eager else 'loading="lazy"')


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
    analytics = ""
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
<symbol id="i-home" viewBox="0 0 24 24"><path d="M4 10.5 12 4l8 6.5V20h-5.5v-6h-5v6H4z"/></symbol>
<symbol id="i-compass" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="m15.5 8.5-2 5-5 2 2-5z"/></symbol>
<symbol id="i-menu" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></symbol>
<symbol id="i-share" viewBox="0 0 24 24"><circle cx="6" cy="12" r="2.2"/><circle cx="17.5" cy="6" r="2.2"/><circle cx="17.5" cy="18" r="2.2"/><path d="m8 11 7.5-4M8 13l7.5 4"/></symbol>
<symbol id="i-sliders" viewBox="0 0 24 24"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></symbol>
<symbol id="i-bell" viewBox="0 0 24 24"><path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0"/></symbol>
<symbol id="i-dice" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="3"/><circle cx="9" cy="9" r="1"/><circle cx="15" cy="15" r="1"/><circle cx="15" cy="9" r="1"/><circle cx="9" cy="15" r="1"/></symbol>
<symbol id="i-euro" viewBox="0 0 24 24"><path d="M17.5 6.5a6.5 6.5 0 1 0 0 11M4.5 10.5h9M4.5 13.5h9"/></symbol>
<symbol id="i-scale" viewBox="0 0 24 24"><path d="M12 4v16M7 20h10M5 7h14M5 7l-2.5 6a3 3 0 0 0 5 0zM19 7l-2.5 6a3 3 0 0 0 5 0z"/></symbol>
<symbol id="i-moon" viewBox="0 0 24 24"><path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z"/></symbol>
<symbol id="i-family" viewBox="0 0 24 24"><circle cx="8" cy="6" r="2.2"/><circle cx="16.5" cy="8.5" r="1.8"/><path d="M4.5 20v-6a3.5 3.5 0 0 1 7 0v6M13.5 20v-4a3 3 0 0 1 6 0v4"/></symbol>
<symbol id="i-heart" viewBox="0 0 24 24"><path d="M12 19.5s-7-4.3-7-9.6A3.9 3.9 0 0 1 12 7.6a3.9 3.9 0 0 1 7 2.3c0 5.3-7 9.6-7 9.6z"/></symbol>
</svg>"""


def ad_slot(site):
    """Emplacement publicitaire : rien n'est affiché tant que AdSense n'est pas configuré dans config.js."""
    if not site.ads_client:
        return ""
    # Masqué et inerte tant que la personne n'a pas accepté (consent.js charge alors le script Google)
    return ('<aside class="ad" aria-label="Publicité" hidden><span class="ad-label">Publicité</span>'
            '<ins class="adsbygoogle" style="display:block" data-ad-client="%s"%s data-ad-format="auto" '
            'data-full-width-responsive="true"></ins></aside>') % (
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


NAV = [("", "Accueil", "home"), ("carte/", "Carte", "map"), ("decouvrir/", "Découvrir", "compass"),
       ("favoris/", "Favoris", "star"), ("plus/", "Plus", "menu")]
NAV_SECTIONS = {
    "carte/": ("carte/", "restaurant/"),
    "decouvrir/": ("decouvrir/", "halal/", "selection/", "guides/", "plats/", "budget/", "ramadan/", "recherche/"),
    "favoris/": ("favoris/", "comparer/"),
    "plus/": ("plus/", "nouveautes/", "alertes/", "transparence/", "proposer/", "reglages/"),
}


def nav_html(site, path):
    """Cinq entrées permanentes : barre horizontale sur ordinateur, barre du bas sur mobile."""
    cur = ""
    for key, prefixes in NAV_SECTIONS.items():
        if any(path.startswith(x) for x in prefixes):
            cur = key
    if path in ("", "on-mange-quoi/"):
        cur = ""
    links = []
    for href, label, ic in NAV:
        attrs = ' aria-current="page"' if href == cur and path != "404.html" else ""
        if href == "plus/":
            attrs += ' id="navAlerts" data-nav="plus"'
        links.append('<a href="%s"%s>%s<span>%s</span></a>' % (e(site.href(href)), attrs, icon(ic), e(label)))
    return '<nav class="p-nav" aria-label="Menu principal">%s</nav>' % "".join(links)


def tools_script(site, tool=""):
    """Outils du site (favoris, comparateur, alertes…). hours.js seulement là où les horaires servent."""
    hours = '<script src="%shours.js" defer></script>\n' % e(site.base) if tool in ("eat", "budget", "plats", "comparer", "alertes", "home", "recherche", "favoris", "decouvrir") else ""
    search = '<script src="%ssearch.js" defer></script>\n' % e(site.base) if tool in ("home", "recherche", "decouvrir") else ""
    return ('<script id="tool-cfg" type="application/json">%s</script>\n%s<script src="%sstorage.js" defer></script>\n<script src="%shalal.js" defer></script>\n<script src="%stools.js" defer></script>\n%s' % (
        json_script({"base": site.base, "tool": tool}), hours, e(site.base), e(site.base), e(site.base), search))


def json_script(x):
    """JSON sûr dans un <script> : « < », « > » et « & » échappés (ni </script>, ni <!--, ni balise injectée)."""
    return json.dumps(x, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def consent_script(site):
    """Services tiers : rien n'est émis si ni AdSense ni GoatCounter ne sont configurés (aucun appel externe)."""
    if not (site.ads_client or site.analytics):
        return ""
    cfg = {"base": site.base}
    if site.ads_client:
        cfg["ads"] = site.ads_client
    if site.analytics:
        cfg["gc"] = site.analytics
    return '<script id="consent-cfg" type="application/json">%s</script>\n<script src="%sconsent.js" defer></script>\n' % (
        json_script(cfg), e(site.base))


def page(site, path, title, desc, body, crumbs=None, jsonld=None, index=True, wide=False, scripts="", foot_extra="", tool=""):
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
    ld_html = "".join('<script type="application/ld+json">%s</script>\n' % json_script(x)
                      for x in lds)
    donate = ('<a class="btn btn-saffron" href="%s" target="_blank" rel="noopener">%s<span>Soutenir Tayyib</span></a>'
              % (e(site.donate), icon("heart"))) if site.donate else ""
    return """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}<link rel="canonical" href="{canonical}">
{verif}<meta name="theme-color" content="#FAF7F2" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#12110F" media="(prefers-color-scheme: dark)">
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
<script>
  try {{ var th = JSON.parse(localStorage.getItem('tayyib.theme') || '"auto"');
    if (th === 'light' || th === 'dark') document.documentElement.setAttribute('data-theme', th); }} catch (e) {{}}
</script>
{ld}</head>
<body class="page">
<a class="skip" href="#contenu">Aller au contenu</a>
{icons}
<header class="p-bar">
  <a class="brand" href="{base}">
    <img class="logo" src="{base}icons/brand-pin.svg" alt="" width="34" height="34">
    <span class="brand-text"><img class="wordmark brand-wordmark" src="{base}icons/brand-wordmark.svg" alt="Tayyib" width="82" height="28"><span class="tagline">Restos halal · Paris &amp; petite couronne</span></span>
  </a>
  {nav}
</header>
<main class="p-main{wide}" id="contenu" tabindex="-1">
{crumbs}
{body}
{ad_bottom}
</main>
<footer class="p-foot">
  <nav class="p-foot-links" aria-label="Parcourir">
    <a href="{base}halal/">Villes et cuisines</a>
    <a href="{base}halal/paris/">Paris</a>
    <a href="{base}halal/hauts-de-seine/">Hauts-de-Seine</a>
    <a href="{base}halal/seine-saint-denis/">Seine-Saint-Denis</a>
    <a href="{base}halal/val-de-marne/">Val-de-Marne</a>
    <a href="{base}guides/">Guides</a>
    <a href="{base}transparence/">Transparence halal</a>
    <a href="{base}proposer/">Contribuer</a>
  </nav>
  {donate}
  <p>Liste issue d’<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> (licence ODbL), mise à jour chaque semaine{updated}. L’information halal indiquée n’est pas une certification : en cas de doute, demandez sur place.</p>
  {foot_extra}<p><a href="{base}mentions-legales.html">Mentions légales</a> · <a href="{base}confidentialite.html">Confidentialité</a>{cookies}</p>
</footer>
{tools}{scripts}{analytics}</body>
</html>
""".format(
        title=e(title), desc=e(desc), canonical=e(site.abs(path)), og=e(site.abs("icons/og.png")),
        robots="" if index else '<meta name="robots" content="noindex, follow">\n',
        verif=('<meta name="google-site-verification" content="%s">\n' % e(site.verification)) if site.verification else "",
        base=e(site.base), ld=ld_html, icons=ICONS, nav=nav_html(site, path), crumbs=crumb_html, body=body,
        donate=donate, updated=(" (dernière modification le %s)" % e(site.updated)) if site.updated else "",
        wide=" p-wide" if wide else "", scripts=scripts, foot_extra=foot_extra, bell=icon("bell"),
        tools=tools_script(site, tool) if path != "404.html" else "",
        analytics=consent_script(site) if path != "404.html" else "",
        cookies=' · <button type="button" class="linkbtn" data-consent-open>Gérer les cookies</button>' if site.ads_client else "",
        ad_bottom=ad_slot(site) if (path not in ("", "404.html", "proposer/")) else "")


# ---------------------------------------------------------------- contenu

def cuisine_labels(it):
    if it.get("kind") in KINDS:
        return [{"boucherie": "Boucherie", "boulangerie": "Boulangerie", "traiteur": "Traiteur"}[it["kind"]]]
    return [CUISINES.get(c, (None, c.replace("_", " ").capitalize(), None))[1] for c in it["cuisines"]]


def kind_of(it):
    if it.get("kind") in KINDS:
        return KINDS[it["kind"]][2]
    if it.get("gastro"):
        return "restaurant gastronomique" if it.get("type") != "fast_food" else "restaurant"
    return "fast-food" if it.get("type") == "fast_food" else ("café" if it.get("type") == "cafe" else "restaurant")


def address_line(it):
    return ", ".join(x for x in [it.get("addr"), " ".join(x for x in [it.get("cp"), it.get("city")] if x)] if x)


def level_badge(it, long=False):
    """Badge de statut. data-halal-expires : le navigateur le repasse en « non vérifié » à l'échéance,
    sans attendre la génération suivante (voir www/tools.js)."""
    lv = it["halal"] if it.get("halal") in LEVELS else "non_verifie"
    exp = (' data-halal-expires="%s" data-expired-label="%s"' % (e(it["halalExpires"]), e((LEVEL_LONG if long else LEVEL)["non_verifie"]))) if it.get("halalExpires") else ""
    return '<span class="lvl lvl-%s"%s>%s</span>' % (e(lv), exp, e((LEVEL_LONG if long else LEVEL)[lv]))


def vu(it, expired_text=None):
    """Attribut posé sur toute mention « vérifié » : tools.js la masque (ou la remplace) le jour où la vérification expire,
    même si la page n'a pas été regénérée depuis."""
    if not it.get("halalExpires"):
        return ""
    return ' data-verified-until="%s"%s' % (e(it["halalExpires"]), (' data-expired-text="%s"' % e(expired_text)) if expired_text else "")


def all_halal_tag(it, tag="span", cls="tag tag-strong"):
    ah = halal_rules.all_halal(it)
    if ah not in ALL_HALAL:
        return ""
    return '<%s%s%s>%s</%s>' % (tag, (' class="%s"' % cls) if cls else "", vu(it) if ah == "verifie" else "", ALL_HALAL[ah], tag)


def badges(it):
    lv = it["halal"] if it.get("halal") in LEVELS else "non_verifie"
    b = [level_badge(it)]
    if all_halal_tag(it):
        b.append(all_halal_tag(it))
    for key, label in (("terrace", "Terrasse"), ("takeaway", "À emporter"), ("delivery", "Livraison")):
        if it.get(key) is True:
            b.append('<span class="tag">%s</span>' % label)
    alc = halal_rules.alcohol(it)
    if alc["value"] is False and alc["nature"] in ("verifie", "declare"):
        b.append('<span class="tag">Sans alcool · %s</span>' % ("vérifié" if alc["nature"] == "verifie" else "déclaré"))
    return '<div class="tags">%s</div>' % "".join(b)


def census_text(it):
    return ("Source consultée le %s" % short_date(it["recensementDate"])) if it.get("recensementDate") else "Recensement documentaire non renseigné"


def coverage_html(site, items):
    """Comptages de la base réelle, sans confondre consultation et certification."""
    total = len(items)
    dated = sum(bool(it.get("recensementDate") and it.get("src")) for it in items)
    verified = sum(it.get("halal") in ("certification", "fournisseurs") for it in items)
    priced = sum(bool(price_info(it)[1]) for it in items)
    cells = [(total, "Adresses répertoriées"), (dated, "Sources consultées et datées"),
             (verified, "Statuts vérifiés (certificat / fournisseur)"), (priced, "Fiches avec prix relevés")]
    return ('<section class="quality-panel" aria-label="État des informations"><h2>Ce que nous savons vraiment</h2>'
            '<div class="quality-grid">%s</div><p>Une fiche recensée n’est pas nécessairement halal vérifiée. '
            'Les informations manquantes restent visibles comme telles. <a href="%s">Notre méthode</a>.</p></section>') % (
        "".join('<div><strong>%d</strong><span>%s</span></div>' % (n, e(label)) for n, label in cells),
        e(site.href("transparence/")))


def card(site, it, extra=None):
    price, measured, date = price_info(it)
    price_label = price or "Prix non renseigné"
    if measured and date:
        price_label += " · relevé le " + short_date(date)
    elif price and not measured and "estimé" not in price:
        price_label += " (non vérifié)"
    meta = ", ".join(cuisine_labels(it)) or "Cuisine non renseignée"
    where = address_line(it) or (it["_loc"][1] if it["_loc"] else DEP_NAME[it["dep"]])
    hrs = hours_summary(it.get("_week")) if it.get("_week") else ""
    return ('<li class="card"><a class="card-name" href="%s">%s</a><p class="card-meta">%s</p>%s'
            '<p class="card-line">%s<span>%s</span></p>%s%s<p class="card-price">%s</p>'
            '<p class="card-census">%s</p></li>') % (
        e(site.href(it["_page"])), e(it["name"]), e(meta),
        (('<p class="card-note">%s</p>' % e(it["note"])) if it.get("note") else "") + (('<p class="card-note">%s</p>' % e(extra(it))) if extra and extra(it) else ""), icon("pin"), e(where),
        ('<p class="card-line">%s<span>%s</span></p>' % (icon("clock"), e(hrs))) if hrs else '<p class="card-line">Horaires non renseignés</p>',
        badges(it), e(price_label), e(census_text(it)))


def cards(site, items, extra=None):
    return '<ul class="cards">%s</ul>' % "".join(card(site, it, extra) for it in sorted(items, key=lambda x: x["name"].lower()))


def family_line(it):
    """« Chaises hautes (communautaire), menu enfant (déclaré) » : uniquement les équipements renseignés présents."""
    fam = family_of(it)
    nat = {"tayyib": "vérifié", "restaurateur": "déclaré", "communaute": "communautaire", "osm": "communautaire"}
    out = []
    for k, label in FAMILY:
        x = fam.get(k)
        if fval(x) is True:
            b = fmeta(x)[0]
            out.append("%s%s" % (label.lower(), (" (%s)" % nat[b]) if b in nat else ""))
    return ("Équipements renseignés : " + ", ".join(out)) if out else ""


def link_grid(links):
    """links : [(libellé, href, nombre)]"""
    return '<ul class="links">%s</ul>' % "".join(
        '<li><a href="%s"><span>%s</span><small>%s</small></a></li>' % (e(h), e(label), n) for label, h, n in links)


def count_txt(n):
    return "1 restaurant" if n == 1 else "%d restaurants" % n


def shop_count(n):
    """Commerces : « 12 adresses », ou un état vide explicite."""
    return "Aucune adresse pour l’instant" if not n else ("1 adresse" if n == 1 else "%d adresses" % n)


def top_cuisines_txt(items, k=4):
    c = Counter(x for it in items for x in it["cuisines"] if x in CUISINES and CUISINES[x][0])
    parts = ["%s (%d)" % (CUISINES[key][1].lower(), n) for key, n in c.most_common(k)]
    return ", ".join(parts)



def safe_url(u):
    """Adresse externe utilisable dans un lien : http(s) uniquement, avec un domaine, sans espace ni guillemet.
    Tout le reste (javascript:, data:, chemin relatif, texte libre) est refusé : None."""
    if not isinstance(u, str):
        return None
    u = u.strip()
    if not re.fullmatch(r"https?://[^\s\"'<>`]+", u, re.I):
        return None
    p = urllib.parse.urlparse(u)
    return u if p.scheme.lower() in ("http", "https") and p.netloc and "." in p.netloc else None


def src_html(by, src, date, src_name=None):
    """« déclaré par le restaurateur · lien · date » (HTML)."""
    parts = []
    if by in BY:
        parts.append(e(BY[by]))
    if src:
        if safe_url(src):
            label = src_name or urllib.parse.urlparse(src).netloc.replace("www.", "")
            parts.append('<a href="%s" target="_blank" rel="noopener nofollow">%s</a>' % (e(src), e(label)))
        else:
            parts.append(e(src))
    if date:
        parts.append(e(short_date(date)))
    return " · ".join(parts)


def report_href(site, it, kind):
    return site.href("proposer/") + "?" + urllib.parse.urlencode({"type": kind, "id": it["id"], "nom": it["name"]})


def passport_html(site, it, level):
    """Passeport halal : synthèse (périmètre, alcool, vérification), puis le détail des 11 informations.
    Chaque ligne dit sa nature (vérifiée, déclarée, communautaire) et sa source ; l'inconnu reste « Non renseigné »."""
    pp = it.get("passport") or {}
    item_src, item_name = it.get("src"), it.get("srcName")
    item_by = "restaurateur" if it.get("halal") == "declare" else ("communaute" if item_src else "osm")
    verified = level in VERIFIED
    rows = {}

    def row(key, label, value, by=None, src=None, date=None, cls="", src_name=None):
        if value in (None, ""):
            rows[key] = (label, "v-unknown", "Non renseigné", "")
        else:
            rows[key] = (label, cls, value, src_html(by, src, date, src_name))

    def yn(v):
        return None if v is None else ("Oui" if v is True else ("Non" if v is False else str(v)))

    body = pp.get("certBody") or (it.get("certBody") and {"v": it["certBody"], "by": "tayyib" if verified else "restaurateur"})
    if body:
        row("body", "Organisme certificateur", fval(body), *fmeta(body, "tayyib" if verified else "restaurateur", None, it.get("verifie") if verified else None))
    elif it.get("cert"):
        row("body", "Organisme certificateur", "%s (indiqué par des contributeurs, non vérifié)" % it["cert"], "osm")
    else:
        row("body", "Organisme certificateur", None)
    ref = pp.get("certRef")
    row("ref", "Certificat", fval(ref), *fmeta(ref, "tayyib"))
    until = pp.get("certUntil")
    if until and fval(until):
        expired = bool(it.get("halalExpired"))
        row("until", "Validité", "Arrivé à échéance : à renouveler" if expired else "Jusqu’au %s" % short_date(fval(until)),
            *fmeta(until, "tayyib"), cls="v-no" if expired else "")
    else:
        row("until", "Validité", None)
    sup = pp.get("supplier")
    row("supplier", "Fournisseur de viande", fval(sup), *fmeta(sup, "restaurateur"))
    docs = pp.get("docs")
    if docs and fval(docs):
        v = fval(docs)
        row("docs", "Justificatifs", ", ".join(v) if isinstance(v, list) else v, *fmeta(docs, "tayyib", None, it.get("verifie")))
    else:
        rows["docs"] = ("Justificatifs", "v-unknown", "Aucun justificatif consulté par Tayyib", "")
    per = pp.get("perimetre")
    if per and fval(per):
        txt = {"integral": "Toute la carte", "partiel": "Certains produits seulement"}.get(fval(per), fval(per))
        if fval(per) == "partiel" and it.get("partielNote"):
            txt += " (%s)" % it["partielNote"]
        row("per", "Périmètre halal", txt, *fmeta(per, "restaurateur"))
    elif level == "partiel":
        row("per", "Périmètre halal", "Certains produits seulement" + ((" (%s)" % it["partielNote"]) if it.get("partielNote") else ""),
            item_by, item_src, None, "v-limited", item_name)
    elif it.get("halalOnly"):
        row("per", "Périmètre halal", "Toute la carte, selon OpenStreetMap (non vérifié)", "osm")
    else:
        row("per", "Périmètre halal", None)
    nh = pp.get("nonHalalMeat")
    row("nonhalal", "Viandes non halal sur place", yn(fval(nh)) if nh is not None else None, *fmeta(nh, "restaurateur"),
        cls=("v-no" if fval(nh) else "v-yes") if nh is not None and fval(nh) is not None else "")
    alc = halal_rules.alcohol(it)
    if alc["value"] is not None:
        a_by = {"verifie": "tayyib", "declare": "restaurateur"}.get(alc["nature"]) or (item_by if it.get("manual") else "osm")
        a_meta = fmeta(pp.get("alcohol"), a_by) if pp.get("alcohol") is not None else (a_by, item_src if it.get("manual") else None, None)
        row("alc", "Alcool servi", yn(alc["value"]), *a_meta, src_name=item_name if it.get("manual") else None)
    else:
        row("alc", "Alcool servi", None)
    ac = pp.get("alcoolCuisine")
    row("alccuis", "Alcool utilisé en cuisine", yn(fval(ac)) if ac is not None else None, *fmeta(ac, "restaurateur"))
    prep = pp.get("preparation")
    row("prep", "Risque de contamination croisée", fval(prep), *fmeta(prep, "restaurateur"))
    if it.get("verifie") and (verified or it.get("halalExpired")):
        row("check", "Dernière vérification", short_date(it["verifie"]) + (" (expirée)" if it.get("halalExpired") else ""), "tayyib",
            cls="v-no" if it.get("halalExpired") else "")
    else:
        rows["check"] = ("Dernière vérification", "v-unknown", "Jamais vérifié par Tayyib", "")

    def dl(keys, cls):
        return '<dl class="passport %s">%s</dl>' % (cls, "".join(
            '<div><dt>%s</dt><dd class="%s">%s%s</dd></div>' % (e(rows[k][0]), e(rows[k][1]), e(rows[k][2]),
                                                                ('<small>%s</small>' % rows[k][3]) if rows[k][3] else "")
            for k in keys))
    order = ["body", "ref", "until", "supplier", "docs", "per", "nonhalal", "alc", "alccuis", "prep", "check"]
    known = sum(1 for k in order if rows[k][1] != "v-unknown")
    # Échéance qui tombe après la génération de la page : avertissement révélé par tools.js le jour venu
    exp_note = ('<p class="notice" data-expiry-note="%s" role="note" hidden>Vérification arrivée à échéance le %s : '
                'ce statut n’est plus garanti et s’affiche « non vérifié » jusqu’à une nouvelle vérification.</p>' % (
                    e(it["halalExpires"]), e(short_date(it["halalExpires"])))) if it.get("halalExpires") else ""
    return exp_note + dl(["per", "alc", "check"], "pp-sum") + (
        '<details class="pp-more"><summary>Tout le passeport : %d information%s renseignée%s sur 11, avec leur source</summary>%s</details>' % (
            known, "s" if known > 1 else "", "s" if known > 1 else "", dl(order, "")))


def family_html(site, it):
    fam = family_of(it)
    known, unknown = [], []
    for key, label in FAMILY:
        x = fam.get(key)
        v = fval(x)
        if v is None or v == "":
            unknown.append(label)
            continue
        txt = "Oui" if v is True else ("Non" if v is False else FAMILY_VALUES.get(v, str(v)))
        cls = "v-yes" if v is True else ("v-no" if v is False else "")
        known.append('<div><dt>%s</dt><dd class="%s">%s<small>%s</small></dd></div>' % (e(label), cls, e(txt), src_html(*fmeta(x))))
    out = '<section class="p-sec" id="famille"><h2>Sorties en famille</h2>'
    if known:
        out += '<dl class="attrs fam">%s</dl>' % "".join(known)
    if unknown:
        out += '<p class="hint">Non renseigné : %s.</p>' % e(", ".join(u.lower() for u in unknown))
    out += '<p><a class="lnk" href="%s">Vous connaissez ce lieu ? Confirmez ou corrigez ces équipements</a></p></section>' % e(report_href(site, it, "famille"))
    return out


def dishes_html(it):
    ds = it.get("dishes") or []
    if not ds:
        return ""
    ok = menu_ok(it)  # prix montrés seulement si le relevé est daté et sourcé ; sinon « Non renseigné »
    rows = "".join('<tr><td>%s</td><td>%s</td></tr>' % (
        e(d.get("name", "")), e(("%s €" % fmt_eur(d["price"])) if ok and isinstance(d.get("price"), (int, float)) else "Non renseigné")) for d in ds)
    if not ok:
        return ('<section class="p-sec" id="carte-plats"><h2>À la carte</h2><table class="dishes"><tbody>%s</tbody></table>'
                '<p class="hint">Prix non affichés : relevé sans date ou sans source.</p></section>') % rows
    src = src_html(it.get("menuBy"), it.get("menuSrc"), it.get("menuDate"))
    if it.get("menuScope"):
        src += " · " + e(it["menuScope"])
    return ('<section class="p-sec" id="carte-plats"><h2>À la carte</h2><table class="dishes"><tbody>%s</tbody></table>'
            '<p class="hint">Prix relevés%s. Ils peuvent avoir changé : vérifiez sur place.</p></section>') % (
        rows, (" : " + src) if src else "")


def offers_html(it, today=None):
    today = (today or dt.date.today()).isoformat()
    offers = [o for o in it.get("offers") or [] if str(o.get("to") or "9999-12-31") >= today]
    if not offers:
        return ""
    lis = "".join(
        '<li class="offer" data-to="%s"><span class="kicker">%s</span><strong>%s</strong>%s<small>%s%s</small></li>' % (
            e(o.get("to") or ""), e(OFFER_TYPES.get(o.get("type"), "Offre")), e(o.get("title", "")),
            ('<span class="o-price">%s €</span>' % fmt_eur(o["price"])) if isinstance(o.get("price"), (int, float)) else "",
            e("Du %s au %s" % (short_date(o["from"]), short_date(o["to"]))) if o.get("from") and o.get("to") else "",
            (" · " + src_html(o.get("by") or "restaurateur", o.get("src"), None)) if o.get("src") or o.get("by") else "")
        for o in offers)
    return '<section class="p-sec" id="offres"><h2>Offres en cours</h2><ul class="offers-list">%s</ul></section>' % lis


def restaurant_page(site, it, nearby, ctx):
    loc = it["_loc"]
    where_name = loc[1] if loc else DEP_NAME[it["dep"]]
    where_a = a_loc(where_name) if loc else DEP_IN[it["dep"]]
    kinds = cuisine_labels(it)
    label = it["name"] + ((" (%s)" % it["_suffix"]) if it.get("_suffix") else "")
    title = "%s — %s %s, statut halal : %s | Tayyib" % (label, kind_of(it), where_a, LEVEL.get(it.get("halal"), LEVEL["non_verifie"]))
    desc = "%s, %s%s %s. Statut halal : %s. Consultez les informations disponibles et leurs sources." % (
        it["name"], kind_of(it), (" (%s)" % ", ".join(kinds).lower()) if kinds and kinds != ["Autre"] else "", where_a,
        LEVEL.get(it.get("halal"), LEVEL["non_verifie"]))
    addr = address_line(it)
    route = "https://www.google.com/maps/dir/?api=1&destination=%s,%s" % (it["lat"], it["lon"])
    actions = ['<a class="act act-primary" href="%s" target="_blank" rel="noopener">%s<span>Itinéraire</span></a>' % (e(route), icon("route"))]
    if it.get("phone"):
        actions.append('<a class="act" href="tel:%s">%s<span>Appeler</span></a>' % (e(re.sub(r"[^+\d]", "", it["phone"])), icon("phone")))
    if safe_url(it.get("website")):
        actions.append('<a class="act" href="%s" target="_blank" rel="noopener nofollow">%s<span>Site officiel</span></a>' % (e(safe_url(it["website"])), icon("globe")))
    if safe_url(it.get("menu")):
        actions.append('<a class="act" href="%s" target="_blank" rel="noopener nofollow">%s<span>Menu</span></a>' % (e(safe_url(it["menu"])), icon("list")))
    actions.append('<a class="act" href="%scarte/#r-%s">%s<span>Voir sur la carte</span></a>' % (e(site.base), e(it["id"]), icon("map")))
    actions.append('<button type="button" class="act" data-fav="%s" aria-pressed="false" hidden>%s<span>Favori</span></button>' % (e(it["id"]), icon("star")))
    if it.get("kind") not in KINDS:
        actions.append('<button type="button" class="act" data-cmp="%s" aria-pressed="false" hidden>%s<span>Comparer</span></button>' % (e(it["id"]), icon("scale")))
    actions.append('<button type="button" class="act" data-share="%s" hidden>%s<span>Partager</span></button>' % (e(it["name"]), icon("share")))

    level = it["halal"] if it.get("halal") in LEVELS else "non_verifie"
    help_txt = LEVEL_HELP[level].replace("{body}", (" (%s)" % it["certBody"]) if it.get("certBody") else "")
    if level in ("certification", "fournisseurs") and it.get("verifie"):
        help_txt += " Vérification faite le %s." % fr_date(str(it["verifie"]) + "T00:00:00+00:00")
    if level == "partiel" and it.get("partielNote"):
        help_txt += " " + it["partielNote"]
    if it.get("halalExpired"):
        help_txt += " La vérification a expiré (plus de 12 mois, ou certificat arrivé à échéance) : elle doit être renouvelée."
    if it.get("cert") and level != "certification":
        help_txt += " Certification indiquée par des contributeurs : %s (non vérifiée par Tayyib)." % it["cert"]

    def yn(v):
        if v is True or v == "yes":
            return "v-yes", "Oui"
        if v is False or v == "no":
            return "v-no", "Non"
        if v == "limited":
            return "v-limited", "Partiel"
        return "v-unknown", "Non renseigné"
    ptxt, pver, pdate = price_info(it)
    price_txt = (ptxt + ((" · relevé le %s" % short_date(pdate)) if pver and pdate else "")) if ptxt else "Non renseigné"
    attrs = [
        (label, yn(it.get(key))) for key, label in (
            ("terrace", "Terrasse"), ("takeaway", "Vente à emporter"), ("delivery", "Livraison"),
            ("reservation", "Réservation"), ("wheelchair", "Accès fauteuil roulant"))]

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
        near_html = '<section class="p-sec"><h2>Adresses proches</h2><ul class="near">%s</ul></section>' % "".join(
            '<li><a href="%s">%s</a><span>%s · %s</span></li>' % (
                e(site.href(o["_page"])), e(o["name"]), e(", ".join(cuisine_labels(o))),
                ("%d m" % round(d * 1000, -1)) if d < 1 else ("%.1f km" % d).replace(".", ","))
            for o, d in nearby)

    # Ordre commun à toutes les fiches : identité, statut, adresse, horaires, budget, actions, spécialités,
    # équipements, passeport, sources, adresses proches, signalement. Rien n'est affiché sans donnée.
    body = """<article class="resto">
<header class="p-head">
  <h1>{name}</h1>
  <p class="p-lead">{kind} halal {where_a}{cuis}</p>
  <div class="tags r-status">{level_badge_short}{only_tag}</div>
  {note}
  <p class="addr">{pin}<span>{addr}</span><span class="r-dist" data-dist="{lat},{lon}" hidden></span></p>
  <p class="r-budget">{euro}<span>{budget}</span></p>
</header>
<section class="p-sec r-hours"><h2>Horaires</h2>{hours}</section>
<div class="d-actions">{actions}</div>
{offers}{plats}{dishes}
<section class="p-sec"><h2>Équipements et services</h2><dl class="attrs">{attrs}</dl></section>
{family}
<section class="p-sec" id="passeport"><h2>Passeport halal</h2><div class="halal-box">{level_badge}{only}<p>{help}</p>{hsrc}{recensement}</div>
{passport}
<p class="pp-foot"><a href="{report_halal}">Signaler une information incorrecte ou obsolète</a><span>Un statut ne s’achète pas : <a href="{transp}">comment Tayyib vérifie</a>.</span></p></section>
{ad}
<section class="p-sec"><h2>Informations et sources</h2><p class="src"><span>Fiche {src}{upd}.</span><a href="https://www.openstreetmap.org/{osm}" target="_blank" rel="noopener">Corriger sur OpenStreetMap</a></p></section>
{near}
<section class="p-sec r-report"><h2>Une information est fausse ?</h2><p><a class="btn" href="{report}">Signaler une erreur</a></p></section>
<section class="p-sec"><h2>Voir aussi</h2><ul class="p-more">{more}</ul></section>
</article>""".format(
        level_badge_short=level_badge(it), lat=it["lat"], lon=it["lon"], euro=icon("euro"),
        budget=e(price_txt if ptxt else "Budget non renseigné"),
        only_tag=all_halal_tag(it),
        upd=('<span%s>, vérifiée par Tayyib le %s</span>' % (vu(it), short_date(it["verifie"]))) if it.get("verifie") and it.get("halal") in VERIFIED else "",
        name=e(it["name"]), kind=e(kind_of(it).capitalize()), where_a=e(where_a),
        cuis=e(" · " + ", ".join(kinds)) if kinds and kinds != ["Autre"] else "",
        pin=icon("pin"), addr=e(addr or "Adresse non renseignée (%s) : voir la position sur la carte" % where_name),
        badges=badges(it), actions="".join(actions), level=e(level), level_txt=e(LEVEL_LONG.get(level, level)),
        only=all_halal_tag(it, "strong", ""), help=e(help_txt),
        level_badge=level_badge(it, long=True),
        note=('<p class="p-note">%s</p>' % e(it["note"])) if it.get("note") else "",
        hsrc=('<p>Source de l’information halal : %s</p>' % src_html(None, it["src"], None, it.get("srcName"))) if it.get("src") else "",
        recensement=('<p class="hint">Information halal recensée le <time datetime="%s">%s</time>.</p>%s' % (e(it["recensementDate"]), e(short_date(it["recensementDate"])), ('<p>%s</p>' % e(it["recensementNote"])) if it.get("recensementNote") else "")) if it.get("recensementDate") else '<p class="hint">Date de recensement documentaire non renseignée.</p>',
        passport=passport_html(site, it, level).replace(e(BY["tayyib"]), '<span%s>%s</span>' % (vu(it, "Vérification échue"), e(BY["tayyib"]))) if it.get("halalExpires") else passport_html(site, it, level), report_halal=e(report_href(site, it, "erreur")),
        transp=e(site.href("transparence/")), offers=offers_html(it), dishes=dishes_html(it),
        family=family_html(site, it) if it.get("kind") not in KINDS else "",
        attrs="".join('<div><dt>%s</dt><dd class="%s">%s</dd></div>' % (e(a), e(c), e(v)) for a, (c, v) in attrs),
        hours=hours_html, near=near_html, ad=ad_slot(site), don="", report=e(report_href(site, it, "erreur")),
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
    if safe_url(it.get("website")):
        ld["sameAs"] = safe_url(it["website"])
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
    return page(site, it["_page"], title, desc, body, crumbs, [ld], index=it["_index"], tool="fiche")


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
    # Même navigation que le reste du site (barre du bas sur mobile) ; l'APK garde son propre menu
    extra_icons = '<svg width="0" height="0" style="position:absolute" aria-hidden="true">%s%s</svg>' % (
        re.search(r'<symbol id="i-home".*?</symbol>', ICONS, re.S).group(0), re.search(r'<symbol id="i-compass".*?</symbol>', ICONS, re.S).group(0))
    s = s.replace("<body>", '<body class="has-bnav">\n' + extra_icons, 1)
    s = s.replace('<div class="seg" role="group">', nav_html(site, "carte/") + '\n      <div class="seg" role="group">', 1)
    s = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % e(site.abs("carte/")), s, count=1)
    s = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % e(site.abs("carte/")), s, count=1)
    # Consentement (publicité) et statistiques : uniquement si configurés ; l'APK n'en charge jamais
    s = s.replace("</body>", consent_script(site) + "</body>", 1)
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
        out.append('<li><a class="tile %s" href="%s">%s<span class="ill" aria-hidden="true">Illustration</span><span class="tile-txt"><strong>%s</strong><small>%s</small></span></a></li>' % (
            cls, e(site.href(cuisine_pages[c])), img_tag(dict(photos[c], alt=""), w, h, "tile-img"),
            e(CUISINES[c][1]), e(count_txt(len(by_cuisine[c])))))
    return '<ul class="tiles %s">%s</ul>' % (cls, "".join(out))


def text_links(links):
    """Liste sobre : libellé et nombre, sans boutons."""
    return '<ul class="tlinks">%s</ul>' % "".join(
        '<li><a href="%s">%s</a> <small>%s</small></li>' % (e(h), e(label), n) for label, h, n in links)


def home_page(site, items, ctx, by_cuisine, by_loc, loc_name, sel_pages, sel_items, photos, dist, guides=(), events=None, kind_pages=None):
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

    # Mise en avant : uniquement des statuts déclarés/vérifiés avec une source datée.
    documented = [it for it in items if it.get("recensementDate") and it.get("src")
                  and it.get("halal") in ("declare", "certification", "fournisseurs")]
    documented.sort(key=lambda it: (not price_info(it)[1], not bool(it.get("addr")), it["name"].lower()))
    featured, seen = [], set()
    for it in documented:
        key = re.split(r"\s*[-–·]\s*", it["name"].lower())[0]
        if key not in seen:
            featured.append(it)
            seen.add(key)
        if len(featured) >= 6:
            break
    priced = [it for it in documented if price_info(it)[1]]
    priced_html = ordered_cards(site, priced[:6]) if priced else '<p class="hint">Aucun prix sourcé disponible pour cette sélection.</p>'
    categories = "".join('<li><a href="%s"><strong>%s</strong><span>%d adresses · %d recensées</span></a></li>' %
        (e(site.href(cuisine_pages[c])), e(CUISINES[c][1]), len(by_cuisine[c]),
         sum(bool(it.get("recensementDate") and it.get("src")) for it in by_cuisine[c]))
        for c in order[:16])
    ev_html = ""
    for ev in (events or {}).values():
        if event_active(ev) is False:
            continue
        target = ev.get("page") or (("guides/%s/" % ev["guide"]) if ev.get("guide") else "")
        always = event_active(ev) is True
        ev_html += ('<a class="event" href="%s" data-from="%s" data-to="%s"%s><span class="kicker">%s</span>'
                    '<strong>%s</strong><span class="ev-go">%s</span></a>') % (
            e(site.href(target)), e("" if always else ev.get("from", "")), e("" if always else ev.get("to", "")), "" if always else " hidden",
            e(ev.get("label", "")), e(ev.get("text", "")), "Ouvrir l’espace" if ev.get("page") else "Lire le guide")

    recent = [c for c in load_changes(dist).get("items", []) if c["t"] in ("nouveau", "certification", "offre")][:5]
    by_id_ = {it["id"]: it for it in items}
    body = """{events}
<section class="hero hero-v2">
  <div class="hero-text">
    <p class="eyebrow">Tayyib · Paris &amp; petite couronne</p>
    <h1>Où manger <em>halal</em>, en toute transparence</h1>
    <p class="hero-lead">{n} adresses. Pour chacune, ce qui est vérifié, ce qui est déclaré et ce qui ne l’est pas.</p>
    {search}
    <p class="hero-ex">Essayez : <a href="{base}recherche/?q=couscous+%C3%A0+Paris+19">couscous à Paris 19</a> · <a href="{base}recherche/?q=japonais+ce+soir">japonais ce soir</a> · <a href="{base}recherche/?q=burger+moins+de+15+euros">burger moins de 15 €</a></p>
  </div>
  <div class="hero-art" aria-hidden="true">{hero_imgs}</div>
</section>
<nav class="h-sec" aria-label="Raccourcis">{shortcuts}</nav>
{coverage}
<section class="h-sec" aria-labelledby="h-documented">
  <div class="h-head"><div><p class="kicker">Sources consultées</p><h2 id="h-documented">Adresses à explorer</h2></div>
  <a class="lnk" href="{base}carte/?statut=declare,certification,fournisseurs&amp;vue=liste">Voir les statuts déclarés ou vérifiés</a></div>
  <p class="h-intro">Sélection avec source et date de consultation. Une déclaration du restaurateur ne remplace pas un certificat.</p>
  {featured}
</section>

<section class="h-sec omq-card" aria-labelledby="h-omq">
  <div><p class="kicker">Vous hésitez ?</p><h2 id="h-omq">On mange quoi ?</h2><p>Cinq questions, une adresse, et la raison du choix.</p></div>
  <div class="cta-btns"><a class="btn btn-primary" href="{base}on-mange-quoi/">{dice}<span>Trouver une idée</span></a></div>
</section>

<section class="h-sec" aria-labelledby="h-monde">
  <div class="h-head"><div><p class="kicker">Découvrir</p><h2 id="h-monde">Par cuisine ou par plat</h2></div><a class="lnk" href="{base}decouvrir/">Tout découvrir</a></div>
  <ul class="category-grid">{categories}</ul>
  <p class="hint">Une catégorie décrit la cuisine, pas une preuve halal. Le nombre recensé indique les sources déjà consultées.</p>
</section>

<section class="h-sec" aria-labelledby="h-occ">
  <div class="h-head"><div><p class="kicker">Occasions</p><h2 id="h-occ">Selon le moment</h2></div></div>
  {occasions}
</section>
{ad1}
<section class="h-sec" id="ouverts" aria-labelledby="h-open">
  <div class="h-head"><div><p class="kicker"><span class="dot"></span> En ce moment</p><h2 id="h-open">Ouverts maintenant</h2></div>
    <button type="button" class="btn h-near" id="near">{locate_icon}<span>Autour de moi</span></button></div>
  <p class="h-sub" id="openCount">Chargement des horaires…</p>
  <ul class="cards" id="openList"></ul>
  <p><a class="lnk" href="{base}carte/?ouvert=1">Tous les restaurants ouverts sur la carte</a></p>
</section>

<section class="h-sec" aria-labelledby="h-cheap">
  <div class="h-head"><div><p class="kicker">Cartes et tarifs datés</p><h2 id="h-cheap">Prix relevés</h2></div><a class="lnk" href="{base}budget/">Explorer les budgets</a></div>
  <p class="h-intro">Prix de plats ou menus réellement relevés. Un tarif de plat ne garantit pas le budget d’un repas complet.</p>
  {priced}
</section>
{recent}
<section class="h-sec halal-info" aria-labelledby="h-halal">
  <div class="h-head"><div><p class="kicker">Transparence</p><h2 id="h-halal">Six statuts, jamais une simple mention « halal »</h2></div><a class="lnk" href="{base}transparence/">Comment Tayyib vérifie</a></div>
  <ul class="lvl-row">{levels}</ul>
  <p class="h-intro">Chaque information dit sa nature (vérifiée, déclarée, communautaire) et sa source. Un statut ne s’achète pas.</p>
</section>
<script id="home-data" type="application/json">{hd}</script>""".format(
        events=ev_html, ad1=ad_slot(site), n=n, base=e(site.base), search=usearch_form(site, hero=True, fid="h"),
        hero_imgs=hero_imgs, shortcuts=shortcuts_html(site, sel_pages), dice=icon("dice"), locate_icon=icon("locate"),
        coverage=coverage_html(site, items), categories=categories,
        featured=ordered_cards(site, featured) if featured else '<p class="hint">Aucune fiche avec déclaration datée pour le moment.</p>',
        priced=priced_html, occasions=occasions_html(site, sel_pages, events),
        recent=('<section class="h-sec" aria-labelledby="h-new"><div class="h-head"><div><p class="kicker">Nouveautés</p><h2 id="h-new">Récemment</h2></div><a class="lnk" href="%s">Mes nouveautés</a></div><ul class="alist">%s</ul></section>' % (
            e(site.href("nouveautes/")), "".join(change_line(c, by_id_, site) for c in recent))) if recent else "",
        levels="".join('<li><span class="lvl lvl-%s">%s</span></li>' % (lv, e(LEVEL_LONG[lv])) for lv in LEVELS),
        hd=json_script(hd))

    credits = sorted({ph.get("author") for ph in photos.values() if ph.get("author") and ph.get("author") != "Pexels"})
    foot = '<p>Photos d’illustration : <a href="https://www.pexels.com" target="_blank" rel="noopener">Pexels</a>%s. Elles ne représentent pas les restaurants listés.</p>\n  ' % (
        (" (" + ", ".join(e(c) for c in credits) + ")") if credits else "")
    scripts = ('<script>if (/^#r-/.test(location.hash)) location.replace("%scarte/" + location.hash);</script>\n'
               '<script src="%shome.js" defer></script>\n') % (site.base, e(site.base))
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "Tayyib", "url": site.abs(""),
           "description": "Restaurants halal à Paris et en petite couronne", "inLanguage": "fr-FR"}]
    return page(site, "", "Tayyib — Les bonnes tables halal de Paris et de la petite couronne",
                "Restaurants halal à Paris et en petite couronne : tables gastronomiques, cuisines du monde (marocaine, libanaise, "
                "indienne…) et classiques (pizza, kebab, burger, poulet frit). %d adresses avec horaires et information halal claire." % n,
                body, None, ld, wide=True, scripts=scripts, foot_extra=foot, tool="home")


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
                '<li><strong>%s</strong>%s<p>%s</p>%s</li>' % (
                    e(o["name"]), ('<span>%s</span>' % e(o["where"])) if o.get("where") else "", e(o["text"]),
                    ('<a href="%s" target="_blank" rel="noopener">Source : %s</a>' % (e(safe_url(o.get("src"))), e(o.get("srcName") or "source")))
                    if safe_url(o.get("src")) else "Source : non renseignée") for o in b.get("items", [])))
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
    """Contributions : ajout, signalement, équipements famille, justificatifs, carte et prix, offres datées."""
    fam = "".join('<label class="chip"><input type="checkbox" name="famille" value="%s"><span>%s</span></label>' % (e(l), e(l))
                  for _k, l in FAMILY if _k != "calme")
    offer_types = "".join('<option>%s</option>' % e(l) for k, l in OFFER_TYPES.items())
    form_host = urllib.parse.urlparse(site.form).netloc if site.form else ""
    if site.form:
        how = "Transmission : vous copiez le texte préparé dans le formulaire de contact hébergé par %s (service externe). Une personne de Tayyib le lit et vérifie avant toute publication." % form_host
        send_btn = '<button class="btn btn-primary" type="button" id="proposeSend">Ouvrir le formulaire</button>'
    elif site.contact:
        how = "Transmission : par e-mail depuis votre messagerie, à l’adresse de Tayyib. Une personne le lit et vérifie avant toute publication."
        send_btn = '<button class="btn btn-primary" type="button" id="proposeSend">Ouvrir ma messagerie</button>'
    else:
        how = "Aucun moyen d’envoi n’est encore configuré : le texte préparé reste à copier. Vous pouvez aussi passer par OpenStreetMap."
        send_btn = ""
    body = """<header class="p-head"><p class="kicker">Participer</p><h1>Proposer, signaler, compléter</h1>
<p class="p-lead">Un restaurant manque, une information est fausse ou dépassée, vous êtes restaurateur et voulez compléter votre fiche ? Chaque contribution est vérifiée avant publication.</p></header>
<form class="propose" id="propose">
  <label>Je veux<select name="type" id="ptype">
    <option value="ajout">Ajouter un restaurant ou un commerce</option>
    <option value="erreur">Signaler une information incorrecte ou obsolète</option>
    <option value="famille">Confirmer les équipements pour les familles</option>
    <option value="justificatifs">Restaurateur : envoyer mes justificatifs halal</option>
    <option value="menu">Restaurateur : envoyer ma carte et mes prix</option>
    <option value="offre">Restaurateur : publier une offre ou un menu spécial</option>
  </select></label>
  <label>Nom de l’établissement<input name="nom" required></label>
  <input type="hidden" name="ref">
  <label data-for="ajout erreur justificatifs menu offre">Adresse<input name="adresse" placeholder="Numéro, rue, code postal, ville"></label>
  <label data-for="ajout">Type de cuisine ou plats<input name="cuisine" placeholder="Ex. : marocaine, pizza, poulet frit, boucherie…"></label>
  <label data-for="ajout erreur">Information halal<select name="halal"><option>Certifié (organisme connu)</option><option>Annoncé halal par l’établissement</option><option>Halal partiel (certains produits)</option><option>Information contradictoire</option><option>Je ne sais pas</option></select></label>
  <fieldset class="tf-checks" data-for="famille"><legend>Équipements constatés</legend>{fam}
    <label>Niveau sonore<select name="calme"><option value="">Je ne sais pas</option><option>Calme</option><option>Modéré</option><option>Animé</option></select></label></fieldset>
  <label data-for="justificatifs">Organisme de certification ou fournisseur<input name="organisme" placeholder="Nom de l’organisme ou du fournisseur de viande"></label>
  <label data-for="justificatifs">Date de fin de validité du certificat<input name="validite" type="date"></label>
  <p class="hint" data-for="justificatifs">Joignez le certificat ou les factures de vos fournisseurs à l’e-mail qui va s’ouvrir. Tayyib vérifie le nom, l’adresse, l’organisme et la date de validité. Un statut ne s’achète pas.</p>
  <label data-for="menu">Plats et prix<textarea name="plats" rows="5" placeholder="Un plat par ligne, ex. : Couscous royal — 18 €"></textarea></label>
  <label data-for="offre">Type d’offre<select name="offre_type">{offer_types}</select></label>
  <label data-for="offre">Intitulé et prix<input name="offre" placeholder="Ex. : Menu iftar (chorba, plat, dessert) — 25 €"></label>
  <div class="tf-grid" data-for="offre"><label>Début<input name="debut" type="date"></label><label>Fin<input name="fin" type="date"></label></div>
  <label data-for="ajout erreur justificatifs menu offre">Lien utile (site, Instagram, carte en ligne)<input name="lien" placeholder="Facultatif"></label>
  <label>Votre message<textarea name="message" rows="4" placeholder="Précisez ce qui est faux, ce que vous avez constaté et quand…"></textarea></label>
  <label>Vous êtes<select name="qui"><option>Client</option><option>Restaurateur</option></select></label>
  <p class="hint" id="proposeHow">{how}</p>
  <p class="field-err" id="proposeErr" role="alert"></p>
  <button class="btn btn-primary" type="submit">Préparer l’envoi</button>
  <p class="hint">Vos informations servent uniquement à traiter la contribution. Elles ne sont ni publiées ni revendues. Le brouillon reste dans cet onglet tant qu’il est ouvert.</p>
</form>
<section class="p-sec" id="proposeOut" hidden aria-labelledby="h-out"><h2 id="h-out" tabindex="-1">Votre contribution est prête</h2>
<p id="proposeMsg" role="status"></p>
<label>Texte complet de la contribution<textarea id="proposeText" rows="10" readonly></textarea></label>
<div class="tf-acts"><button class="btn" type="button" id="proposeCopy">Copier le texte</button>{send_btn}</div>
<p class="hint">Rien n’est effacé : vous pouvez revenir au formulaire pour corriger, puis préparer à nouveau l’envoi.</p></section>
<section class="p-sec"><h2>Autre possibilité : OpenStreetMap</h2><p>Tayyib se met à jour chaque lundi à partir d’OpenStreetMap, la carte collaborative. Un restaurant ajouté ou corrigé là-bas, avec la mention halal (diet:halal=yes), apparaît ici la semaine suivante.</p>
<p><a class="lnk" href="https://www.openstreetmap.org/" target="_blank" rel="noopener">Ouvrir OpenStreetMap</a></p></section>
<script>
(function () {{
  var f = document.getElementById('propose'), sel = document.getElementById('ptype'), err = document.getElementById('proposeErr');
  var out = document.getElementById('proposeOut'), msg = document.getElementById('proposeMsg'), txt = document.getElementById('proposeText');
  var FORM = {form}, MAIL = {mail}, DRAFT = 'tayyib.proposer';
  var q = new URLSearchParams(location.search);
  // Brouillon de l'onglet (sessionStorage) : les champs survivent à un aller-retour vers la messagerie ou le formulaire externe
  try {{ var dr = JSON.parse(sessionStorage.getItem(DRAFT) || 'null'); if (dr) Object.keys(dr).filter(function (k) {{ return /^[a-z_]+$/.test(k) && Array.isArray(dr[k]); }}).forEach(function (k) {{
    var els = f.querySelectorAll('[name="' + k + '"]');
    Array.prototype.forEach.call(els, function (el) {{ if (el.type === 'checkbox') el.checked = dr[k].indexOf(el.value) !== -1; else el.value = dr[k][0] || ''; }});
  }}); }} catch (e) {{ /* stockage indisponible : pas de brouillon */ }}
  if (Array.prototype.some.call(sel.options, function (o) {{ return o.value === q.get('type'); }})) sel.value = q.get('type');
  if (q.get('nom')) f.nom.value = q.get('nom');
  if (q.get('id')) f.ref.value = q.get('id');
  if (sel.value === 'justificatifs' || sel.value === 'menu' || sel.value === 'offre') f.qui.value = 'Restaurateur';
  function visible(el) {{ var box = el.closest('[data-for]'); return !(box && box.hidden); }}
  function sync() {{
    Array.prototype.forEach.call(f.querySelectorAll('[data-for]'), function (el) {{
      el.hidden = el.getAttribute('data-for').split(' ').indexOf(sel.value) === -1;
    }});
    f.adresse.required = sel.value === 'ajout';
  }}
  function draft() {{
    var d = {{}};
    Array.prototype.forEach.call(f.elements, function (el) {{
      if (!el.name || el.type === 'submit') return;
      d[el.name] = d[el.name] || [];
      if (el.type === 'checkbox') {{ if (el.checked) d[el.name].push(el.value); }} else d[el.name].push(el.value);
    }});
    try {{ sessionStorage.setItem(DRAFT, JSON.stringify(d)); }} catch (e) {{ /* ignoré */ }}
  }}
  sel.addEventListener('change', sync); sync();
  f.addEventListener('input', draft); f.addEventListener('change', draft);
  function label(el) {{
    var l = el.closest('label'), fs = el.closest('fieldset');
    if (el.type === 'checkbox' && fs) return fs.querySelector('legend').textContent;
    return l ? (l.firstChild.textContent || el.name).trim() : el.name;
  }}
  function compose() {{
    var lines = ['Type : ' + sel.options[sel.selectedIndex].text], seen = {{}};
    Array.prototype.forEach.call(f.elements, function (el) {{
      if (!el.name || el.name === 'type' || el.type === 'submit' || !visible(el)) return;
      var v = el.type === 'checkbox' ? (el.checked ? el.value : '') : String(el.value || '').trim();
      if (!v) return;
      var k = el.name === 'ref' ? 'Identifiant Tayyib' : label(el);
      if (seen[k] != null) {{ lines[seen[k]] += ', ' + v; return; }}
      seen[k] = lines.length; lines.push(k + ' : ' + v);
    }});
    return lines.join('\\n');
  }}
  function check() {{
    if (!f.nom.value.trim()) return [f.nom, 'Indiquez le nom de l’établissement.'];
    if (f.adresse.required && !f.adresse.value.trim()) return [f.adresse, 'Indiquez l’adresse de l’établissement à ajouter.'];
    if (visible(f.lien) && f.lien.value.trim() && !/^https?:\\/\\/[^\\s"'<>]+\\.[^\\s"'<>]+$/i.test(f.lien.value.trim())) return [f.lien, 'Le lien doit commencer par http:// ou https://.'];
    if (visible(f.debut) && f.debut.value && f.fin.value && f.fin.value < f.debut.value) return [f.fin, 'La date de fin de l’offre précède sa date de début.'];
    if (visible(f.offre) && !f.offre.value.trim()) return [f.offre, 'Indiquez l’intitulé de l’offre.'];
    return null;
  }}
  f.addEventListener('submit', function (ev) {{
    ev.preventDefault();
    var bad = check();
    if (bad) {{ err.textContent = bad[1]; bad[0].setAttribute('aria-invalid', 'true'); bad[0].focus(); return; }}
    err.textContent = ''; Array.prototype.forEach.call(f.querySelectorAll('[aria-invalid]'), function (el) {{ el.removeAttribute('aria-invalid'); }});
    draft();
    txt.value = compose(); out.hidden = false;
    msg.textContent = FORM ? 'Le formulaire de contact s’ouvre dans un nouvel onglet quand vous cliquez sur « Ouvrir le formulaire ». Il ne reçoit pas vos réponses automatiquement : copiez le texte ci-dessous et collez-le dans son champ message.'
      : MAIL ? 'Cliquez sur « Ouvrir ma messagerie » : le message s’ouvre prêt à envoyer à ' + MAIL + '. Si votre messagerie ne s’ouvre pas ou coupe le texte, copiez-le et envoyez-le vous-même à cette adresse.'
      : 'L’envoi en ligne n’est pas encore ouvert. Conservez ce texte (bouton Copier) ou ajoutez l’établissement sur OpenStreetMap.';
    document.getElementById('h-out').focus();
  }});
  document.getElementById('proposeCopy').addEventListener('click', function () {{
    txt.select();
    var done = function () {{ msg.textContent = 'Texte copié.'; }};
    if (navigator.clipboard) navigator.clipboard.writeText(txt.value).then(done, function () {{ document.execCommand('copy'); done(); }});
    else {{ document.execCommand('copy'); done(); }}
  }});
  var send = document.getElementById('proposeSend');
  if (send) send.addEventListener('click', function () {{
    if (FORM) window.open(FORM, '_blank', 'noopener');
    else location.href = 'mailto:' + MAIL + '?subject=' + encodeURIComponent('Tayyib [' + sel.value + '] ' + f.nom.value.trim()) + '&body=' + encodeURIComponent(txt.value);
  }});
}})();
</script>""".format(form=json_script(site.form), mail=json_script(site.contact), fam=fam, offer_types=offer_types, how=e(how), send_btn=send_btn)
    return page(site, "proposer/", "Proposer un restaurant halal ou signaler une erreur | Tayyib",
                "Ajoutez un restaurant halal à Tayyib, signalez une information fausse ou dépassée. Restaurateurs : justificatifs, carte et prix, offres.",
                body, [("Tayyib", ""), ("Proposer", "proposer/")])


def list_ld(site, items):
    return {"@context": "https://schema.org", "@type": "ItemList", "numberOfItems": len(items),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": site.abs(it["_page"]), "name": it["name"]}
                                for i, it in enumerate(sorted(items, key=lambda x: x["name"].lower()))]}


# ---------------------------------------------------------------- outils (pages interactives)

BUDGETS = [("0-10", "Moins de 10 €"), ("10-15", "10 à 15 €"), ("15-20", "15 à 20 €"), ("20-30", "20 à 30 €"),
           ("30-50", "30 à 50 €"), ("50-", "Plus de 50 €")]
CHANGE_TYPES = {"nouveau": "Nouveau dans Tayyib", "statut": "Statut halal modifié", "certification": "Certification vérifiée",
                "offre": "Nouvelle offre", "infos": "Informations modifiées", "menu": "Carte mise à jour",
                "ferme": "Retiré de la liste", "evenement": "Événement"}
POPULAR_DISHES = ["Couscous", "Entrecôte", "Ramen", "Tacos", "Burger", "Brunch", "Sushi", "Biryani", "Barbecue coréen",
                  "Raclette", "Tartiflette", "Fondue savoyarde", "Bœuf bourguignon", "Pizza", "Kebab", "Poulet frit"]


def load_data_file(name, default):
    try:
        with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_meta(dist, cuisine_pages, events):
    """data/meta.json : libellés et dictionnaire des plats pour les outils du site."""
    plats = load_data_file("plats.json", {})
    meta = {
        "cuisines": {c: v[1] for c, v in CUISINES.items()},
        "cuisineFamily": {c: CUISINES[c][3] for c in cuisine_pages if CUISINES[c][3]},
        "cuisinePages": {cuisine_pages[c].split("/")[1]: CUISINES[c][1] for c in cuisine_pages},
        "levels": LEVEL, "levelsLong": LEVEL_LONG,
        "kinds": {k: v[2].capitalize() for k, v in KINDS.items()},
        "offerTypes": OFFER_TYPES, "changeTypes": CHANGE_TYPES,
        "plats": plats.get("plats", {}), "stop": plats.get("stop", []),
        "events": {k: {kk: v.get(kk) for kk in ("label", "from", "to", "text", "guide")} for k, v in (events or {}).items()
                   if event_active(v) is not False},
    }
    with open(os.path.join(dist, "data", "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, separators=(",", ":"))


def event_active(ev, today=None):
    """True : visible ; False : désactivé ; None : visible seulement entre from et to (mode « auto »)."""
    mode = ev.get("active", "auto")
    if mode in (True, "on"):
        return True
    if mode in (False, "off"):
        return False
    return None


def tool_head(kicker, title, lead):
    return '<header class="p-head"><p class="kicker">%s</p><h1>%s</h1><p class="p-lead">%s</p></header>' % (e(kicker), e(title), e(lead))


def cuisine_options(cuisine_pages, by_cuisine):
    out = []
    for fam, label in (("monde", "Cuisines du monde"), ("classique", "Les classiques")):
        cs = sorted([c for c in cuisine_pages if CUISINES[c][3] == fam], key=lambda c: slugify(CUISINES[c][1]))
        out.append('<optgroup label="%s">%s</optgroup>' % (e(label), "".join(
            '<option value="%s">%s (%d)</option>' % (e(c), e(CUISINES[c][1]), len(by_cuisine[c])) for c in cs)))
    return "".join(out)


def eat_page(site, cuisine_pages, by_cuisine):
    budgets = "".join('<option value="%s">%s</option>' % (v, e(l)) for v, l in BUDGETS)
    checks = "".join('<label class="chip"><input type="checkbox" name="%s"><span>%s</span></label>' % (n, e(l)) for n, l in (
        ("noalc", "Sans alcool confirmé"), ("full", "Tout halal vérifié ou déclaré"), ("veg", "Options végétariennes"), ("open", "Ouvert maintenant")))
    fam = "".join('<label class="chip"><input type="checkbox" name="fam" value="%s"><span>%s</span></label>' % (k, e("Ambiance calme" if k == "calme" else l))
                  for k, l in FAMILY)
    body = tool_head("Décider", "On mange quoi ?", "Cinq questions, une adresse. Chaque critère est respecté : Tayyib ne l’assouplit jamais sans vous.") + """
<form class="tool-form loading" id="eat" novalidate>
  <div class="tf-grid">
    <label>Où ?<select name="where"><option value="near">Autour de moi</option><option value="" selected>Paris et petite couronne</option></select></label>
    <label>Budget par personne<select name="budget"><option value="">Peu importe</option>{budgets}</select></label>
    <label>Envie<select name="envie"><option value="">Peu importe</option>{cuisines}</select></label>
    <label>Nombre de personnes<input name="people" type="number" min="1" max="60" step="1" value="2" inputmode="numeric" required></label>
    <label>Exigence halal<select name="halal"><option value="all">Toutes les adresses</option><option value="declared">Déclaré par le restaurateur ou vérifié</option><option value="verified">Vérifié par Tayyib uniquement</option></select></label>
  </div>
  <details class="tf-adv"><summary>Plus de critères</summary>
    <div class="tf-grid">
      <label id="eatRadius">Rayon autour de moi<select name="radius"><option value="0.5">500 m</option><option value="1">1 km</option><option value="2" selected>2 km</option><option value="5">5 km</option></select></label>
      <label>Ambiance<select name="ambiance"><option value="">Peu importe</option><option value="table">À table, prendre le temps</option><option value="rapide">Sur le pouce</option><option value="terrasse">En terrasse</option><option value="gastro">Gastronomique</option></select></label>
    </div>
    <fieldset class="tf-checks"><legend>Préférences</legend>{checks}</fieldset>
    <fieldset class="tf-checks"><legend>Besoins des familles (chaque équipement coché est exigé)</legend>{fam}</fieldset>
  </details>
  <p class="hint" id="eatPrefsNote" hidden>Vos préférences enregistrées sont préremplies. Vous pouvez les changer pour cette recherche.</p>
  <div class="tf-acts"><button class="btn btn-primary" type="submit">{search}<span>Trouver une adresse</span></button>
    <button class="btn btn-saffron" type="button" id="eatSurprise">{dice}<span>Surprends-moi</span></button></div>
</form>
<div id="eatResult" class="tool-out" aria-live="polite"></div>
<section class="p-sec"><h2>Comment Tayyib choisit</h2>
<p>Parmi les adresses qui respectent tous vos critères, Tayyib en tire une au hasard et explique pourquoi elle correspond. « Autre idée » ne repropose pas une adresse déjà vue tant qu’il en reste d’autres. « Surprends-moi » garde vos contraintes (lieu, budget, statut halal, préférences, groupe) et ne laisse au hasard que l’envie et l’ambiance. Aucun restaurant ne paie pour être proposé.</p>
<p>Le budget compte les prix moyens vérifiés, les menus en cours et les fourchettes estimées (signalées comme telles) ; le prix d’un seul plat ne suffit pas à garantir un repas dans votre budget. Votre position reste sur votre appareil.</p></section>""".format(
        budgets=budgets, cuisines=cuisine_options(cuisine_pages, by_cuisine), checks=checks, fam=fam, search=icon("search"), dice=icon("dice"))
    return page(site, "on-mange-quoi/", "On mange quoi ? Une idée de restaurant halal à Paris | Tayyib",
                "Vous ne savez pas où manger ? Indiquez votre quartier, votre budget et vos envies : Tayyib vous propose un restaurant halal à Paris ou en petite couronne, et explique pourquoi.",
                body, [("Tayyib", ""), ("On mange quoi ?", "on-mange-quoi/")], tool="eat")


def budget_page(site):
    chips = "".join('<label class="chip"><input type="radio" name="tranche" value="%s"%s><span>%s</span></label>' % (
        v, " checked" if v == "10-15" else "", e(l)) for v, l in BUDGETS)
    body = tool_head("Petits et grands budgets", "Manger selon son budget", "Choisissez une tranche, ou indiquez un budget total pour votre groupe. Les prix vérifiés sont séparés des prix estimés.") + """
<form class="tool-form" id="budget" novalidate>
  <fieldset class="tf-checks"><legend>Budget par personne</legend>{chips}<label class="chip"><input type="radio" name="tranche" value="perso"><span>Personnalisé</span></label></fieldset>
  <div class="tf-grid">
    <label>Minimum (€)<input name="min" inputmode="decimal" placeholder="0" aria-describedby="budgetErr"></label>
    <label>Maximum (€)<input name="max" inputmode="decimal" placeholder="Sans limite" aria-describedby="budgetErr"></label>
    <p class="field-err" id="budgetErr" role="alert"></p>
    <label>Où ?<select name="where"><option value="">Paris et petite couronne</option></select></label>
    <label>Type de cuisine<select name="cuisine"><option value="">Toutes</option></select></label>
  </div>
  <fieldset class="tf-checks"><legend>Promotions</legend><label class="chip"><input type="checkbox" name="promo"><span>Seulement avec une offre en cours</span></label></fieldset>
  <fieldset class="tf-global"><legend>Ou un budget global</legend>
    <label>Budget total (€)<input name="total" inputmode="decimal" placeholder="Ex. : 80"></label>
    <label>Convives<input name="guests" type="number" min="1" max="60" value="4" inputmode="numeric"></label>
    <button type="button" class="btn" id="budgetGlobal">Calculer par personne</button>
    <p class="hint" id="globalMsg" aria-live="polite"></p></fieldset>
</form>
<div id="budgetResult" class="tool-out" aria-live="polite"><p class="hint">Chargement…</p></div>
<section class="p-sec"><h2>D’où viennent les prix ?</h2>
<p><strong>Prix moyen vérifié</strong> : par personne, relevé avec sa date et sa source. <strong>Menus et formules</strong> : offres datées des restaurateurs. <strong>Fourchette estimée</strong> : déduite du type d’établissement, à confirmer sur place. <strong>Prix d’un plat</strong> : affiché à part, car un plat à 8 € ne garantit pas un repas à moins de 10 €. Restaurateur ? <a href="{menu}">Envoyez votre carte et vos prix</a>.</p></section>""".format(
        chips=chips, menu=e(site.href("proposer/") + "?type=menu"))
    return page(site, "budget/", "Restaurants halal selon votre budget à Paris : moins de 10 €, 15 €, 30 € | Tayyib",
                "Trouvez un restaurant halal à Paris selon votre budget par personne ou pour un groupe. Prix vérifiés et prix estimés clairement distingués.",
                body, [("Tayyib", ""), ("Selon mon budget", "budget/")], tool="budget")


def plats_page(site):
    chips = "".join('<button type="button" class="chip" data-dish="%s">%s</button>' % (e(d), e(d)) for d in POPULAR_DISHES)
    body = tool_head("Recherche par plat", "Envie d’un plat précis ?", "Recherchez un plat : les résultats distinguent les plats relevés sur une carte et les indications de spécialités ou d’OpenStreetMap. Les menus sont encore peu documentés.") + """
<form class="tool-form tf-search" id="plat" role="search">
  <label class="sr" for="platQ">Plat recherché</label>
  <input id="platQ" name="q" type="search" placeholder="Ex. : entrecôte, ramen, bœuf bourguignon…" autocomplete="off" enterkeyhint="search">
  <button class="btn btn-primary" type="submit">{search}<span>Chercher</span></button>
</form>
<p class="chips">{chips}</p>
<div id="platResult" class="tool-out" aria-live="polite"></div>
<section class="p-sec"><h2>Une recherche honnête</h2>
<p>Un restaurant apparaît seulement si le plat figure sur sa carte, dans ses spécialités citées par une source, ou dans OpenStreetMap. Tayyib ne devine pas qu’un restaurant marocain sert du couscous ou qu’un japonais sert des ramens. La recherche comprend les fautes de frappe et les phrases (« je veux manger un bon couscous »).</p></section>""".format(
        search=icon("search"), chips=chips)
    return page(site, "plats/", "Chercher un plat halal à Paris : ramen, entrecôte, couscous… | Tayyib",
                "Recherchez un plat plutôt qu’un restaurant : ramen, entrecôte, couscous, tacos, brunch… Les restaurants halal de Paris qui le proposent vraiment.",
                body, [("Tayyib", ""), ("Chercher un plat", "plats/")], tool="plats")


def compare_page(site):
    body = tool_head("Comparer", "Comparateur de restaurants", "Jusqu’à quatre restaurants côte à côte : prix, distance, statut halal, alcool, horaires, services, familles…") + """
<form class="tool-form tf-search" id="cmpAdd">
  <label class="sr" for="cmpQ">Ajouter un restaurant</label>
  <input id="cmpQ" name="q" list="cmpNames" placeholder="Nom du restaurant à ajouter" autocomplete="off">
  <datalist id="cmpNames"></datalist>
  <button class="btn btn-primary" type="submit">{plus}<span>Ajouter</span></button>
  <button class="btn" type="button" id="cmpGeo">{locate}<span>Distances</span></button>
</form>
<div class="cmp-ctl">
  <label class="sr" for="cmpFav">Ajouter depuis mes favoris</label><select id="cmpFav"></select><button type="button" class="btn" id="cmpFavAdd">Ajouter</button>
  <label class="chip"><input type="checkbox" id="cmpDiff"><span>Seulement les différences</span></label>
  <label class="chip"><input type="checkbox" id="cmpEmpty" checked><span>Masquer les critères inconnus partout</span></label>
  <button type="button" class="btn" id="cmpShare">{share}<span>Partager</span></button>
</div>
<div id="cmpResult" class="tool-out" aria-live="polite"><p class="hint">Chargement…</p></div>""".format(plus=icon("plus"), locate=icon("locate"), share=icon("share"))
    return page(site, "comparer/", "Comparer des restaurants halal | Tayyib",
                "Comparez jusqu’à quatre restaurants halal de Paris : prix, statut halal, alcool, horaires, services et accueil des familles.",
                body, [("Tayyib", ""), ("Favoris", "favoris/"), ("Comparer", "comparer/")], index=False, tool="comparer")


def alerts_form():
    types = "".join('<label class="chip"><input type="checkbox" name="type" value="%s"><span>%s</span></label>' % (v, e(l)) for v, l in (
        ("nouveau", "Nouvelles adresses"), ("certification", "Nouvelles certifications"), ("statut", "Changements de statut halal"),
        ("offre", "Promotions et menus spéciaux"), ("favori", "Changements sur mes favoris"), ("evenement", "Événements (Ramadan…)")))
    return """<form class="tool-form" id="alerts">
  <label class="sw"><input type="checkbox" name="on" role="switch"><span>Suivre les nouveautés qui me concernent</span></label>
  <div id="alertBody">
  <div class="tf-grid">
    <label>Zone<select name="zone"><option value="all">Paris et petite couronne</option><option value="near">Autour de moi</option><option value="loc">Un quartier ou une ville</option></select></label>
    <label id="alertNear">Rayon<select name="radius"><option value="1">1 km</option><option value="2">2 km</option><option value="3" selected>3 km</option><option value="5">5 km</option><option value="10">10 km</option></select></label>
    <label id="alertLoc">Quartier ou ville<select name="loc"><option value="">Choisir…</option></select></label>
    <label>Pastille sur « Plus »<select name="freq"><option value="immediat">Dès qu’il y a du nouveau</option><option value="jour">Au plus une fois par jour</option><option value="semaine">Au plus une fois par semaine</option></select></label>
  </div>
  <fieldset class="tf-checks"><legend>Ce qui m’intéresse</legend>%s</fieldset>
  <fieldset class="tf-checks"><legend>Catégories (aucune cochée = toutes)</legend><div id="alertCats" class="chips"></div></fieldset>
  </div>
  <p class="field-err" id="alertErr" role="alert"></p>
  <div class="tf-acts"><button class="btn btn-primary" type="submit">Enregistrer</button>
    <button class="btn" type="button" id="alertRead">Tout marquer comme lu</button>
    <button class="btn" type="button" id="alertReset">Effacer mes réglages</button></div>
</form>""" % types


def alerts_page(site):
    """Ancienne adresse des alertes : renvoie vers « Mes nouveautés » (les liens déjà partagés restent valables)."""
    target = site.href("nouveautes/") + "#pour-vous"
    body = '<h1>Mes nouveautés</h1><p class="notice">Les alertes font maintenant partie de <a href="%s">Mes nouveautés</a>.</p>' % e(target)
    html_ = page(site, "alertes/", "Mes nouveautés | Tayyib", "Les alertes de Tayyib sont dans « Mes nouveautés ».", body, None, index=False)
    return html_.replace("<head>", '<head>\n<meta http-equiv="refresh" content="0; url=%s">' % e(target), 1)


def load_changes(dist):
    try:
        with open(os.path.join(dist, "data", "changes.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"items": []}


def change_line(c, by_id, site):
    it = by_id.get(c.get("id"))
    name = ('<a href="%s">%s</a>' % (e(site.href(it["_page"])), e(c["name"]))) if it else "<strong>%s</strong>" % e(c.get("name", ""))
    if c["t"] in ("statut", "certification"):
        detail = "%s → %s" % (LEVEL.get(c.get("from"), c.get("from")), LEVEL.get(c.get("to"), c.get("to")))
    elif c["t"] == "offre":
        detail = c.get("offer", "")
    elif c.get("fields"):
        detail = ", ".join(c["fields"])
    else:
        detail = c.get("loc") or ""
    return '<li><span class="kicker">%s · %s</span>%s%s</li>' % (
        e(CHANGE_TYPES.get(c["t"], c["t"])), e(short_date(c["d"])), name, ('<small>%s</small>' % e(detail)) if detail else "")


def nouveautes_page(site, changes, by_id):
    """« Mes nouveautés » : réglages locaux (ce qui me concerne) et journal public des changements."""
    its = changes.get("items", [])[:80]
    lst = '<ul class="alist">%s</ul>' % "".join(change_line(c, by_id, site) for c in its) if its else (
        '<p class="empty">Le suivi des changements démarre à la prochaine mise à jour du lundi.</p>')
    body = tool_head("Suivi", "Mes nouveautés", "Nouvelles adresses, statuts halal modifiés, certifications et offres : ce qui vous concerne d’abord, puis tout le journal.") + """
<section class="p-sec" id="pour-vous" aria-labelledby="h-pv"><h2 id="h-pv">Pour vous</h2>
<p class="hint">Vos réglages restent sur cet appareil : pas de compte, pas d’e-mail, pas de notification en arrière-plan. Les nouveautés s’affichent quand vous ouvrez Tayyib, avec une pastille sur « Plus ».</p>
%s
<div id="alertsResult" class="tool-out" aria-live="polite"></div></section>
<section class="p-sec" aria-labelledby="h-all"><h2 id="h-all">Toutes les nouveautés</h2>
<p><a class="lnk" href="%s">Suivre avec un lecteur de flux (RSS)</a></p>%s</section>""" % (alerts_form(), e(site.href("nouveautes/feed.xml")), lst)
    return page(site, "nouveautes/", "Mes nouveautés : restaurants halal ajoutés et modifiés | Tayyib",
                "Les nouveaux restaurants halal de Paris et de la petite couronne, les certifications vérifiées et les offres, semaine après semaine.",
                body, [("Tayyib", ""), ("Plus", "plus/"), ("Mes nouveautés", "nouveautes/")], tool="alertes")


def feed_xml(site, changes, by_id):
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0"><channel>', "<title>Tayyib : nouveautés</title>",
           "<link>%s</link>" % html.escape(site.abs("nouveautes/")),
           "<description>Restaurants halal ajoutés et modifiés à Paris et en petite couronne</description><language>fr-FR</language>"]
    for c in changes.get("items", [])[:50]:
        it = by_id.get(c.get("id"))
        link = site.abs(it["_page"]) if it else site.abs("nouveautes/")
        try:
            pub = dt.datetime.fromisoformat(c["d"][:10]).strftime("%a, %d %b %Y 08:00:00 +0000")
        except ValueError:
            pub = ""
        out.append("<item><title>%s</title><link>%s</link><guid isPermaLink=\"false\">%s</guid><pubDate>%s</pubDate></item>" % (
            html.escape("%s : %s" % (CHANGE_TYPES.get(c["t"], c["t"]), c.get("name", ""))), html.escape(link),
            html.escape("%s-%s-%s" % (c.get("id"), c["t"], c["d"])), pub))
    out.append("</channel></rss>")
    return "\n".join(out) + "\n"


def sunset_paris(day):
    """Heure du coucher du soleil à Paris (algorithme de la NOAA), en minutes, heure de Paris."""
    lat, lon = 48.8566, 2.3522
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
            - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    la = math.radians(lat)
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(decl)) - math.tan(la) * math.tan(decl)))
    utc = 720 - 4 * (lon - ha) - eqt
    try:
        from zoneinfo import ZoneInfo
        off = dt.datetime(day.year, day.month, day.day, 18, tzinfo=ZoneInfo("Europe/Paris")).utcoffset().total_seconds() / 60
    except Exception:  # noqa: BLE001
        off = 60
    return int(round(utc + off))


def ramadan_page(site, ev, items, sel_items, sel_pages):
    mode = event_active(ev)
    start, end = ev.get("start"), ev.get("end")
    closed = mode is False
    try:
        d0, d1 = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    except (TypeError, ValueError):
        d0 = d1 = None
    head = tool_head("Espace saisonnier", ev.get("label", "Ramadan"), "Menus iftar et suhoor, buffets, offres, restaurants ouverts tard, réservations de groupe et heures de rupture du jeûne à Paris.")
    if closed:
        body = head + '<p class="empty">L’espace Ramadan est fermé pour le moment. Il rouvrira à l’approche du mois de Ramadan.</p>'
        return page(site, "ramadan/", "Espace Ramadan | Tayyib", "Restaurants halal pour l’iftar à Paris.", body,
                    [("Tayyib", ""), ("Ramadan", "ramadan/")], index=False)
    parts = [head]
    if ev.get("dates"):
        official = ev.get("datesStatus") == "officielles"
        parts.append('<p class="notice"><strong>%s.</strong> %s%s</p>' % (
            "Dates officielles" if official else "Dates prévisionnelles, à confirmer", e(ev["dates"]),
            (' <a href="%s" target="_blank" rel="noopener nofollow">Source</a>' % e(ev["datesSrc"])) if ev.get("datesSrc") else ""))
    # Offres datées publiées par les restaurateurs
    offers = []
    for it in items:
        for o in it.get("offers") or []:
            if o.get("type") in ("iftar", "suhoor", "buffet", "promo", "menu") and (not d0 or ((o.get("to") or end) >= start and (o.get("from") or start) <= end)):
                offers.append((it, o))
    offers.sort(key=lambda x: (x[1].get("price") is None, x[1].get("price") or 0, x[0]["name"]))
    parts.append('<section class="p-sec" id="offres"><h2>Menus iftar, suhoor, buffets et offres</h2>')
    if offers:
        parts.append('<ul class="offers-list">%s</ul>' % "".join(
            '<li class="offer" data-to="%s"><span class="kicker">%s</span><strong><a href="%s">%s</a> — %s</strong>%s<small>%s%s</small></li>' % (
                e(o.get("to") or ""), e(OFFER_TYPES.get(o.get("type"), "Offre")), e(site.href(it["_page"])), e(it["name"]), e(o.get("title", "")),
                ('<span class="o-price">%s €</span>' % fmt_eur(o["price"])) if isinstance(o.get("price"), (int, float)) else "",
                e("Du %s au %s" % (short_date(o["from"]), short_date(o["to"]))) if o.get("from") and o.get("to") else "",
                (" · " + src_html(o.get("by") or "restaurateur", o.get("src"), None)) if o.get("src") or o.get("by") else "")
            for it, o in offers))
    else:
        parts.append('<p class="empty">Aucune offre publiée pour l’instant. Les offres apparaissent ici dès qu’un restaurateur les transmet, avec leurs dates, et disparaissent d’elles-mêmes une fois terminées.</p>')
    parts.append('<p><a class="btn" href="%s">Restaurateur : publier votre offre Ramadan</a></p></section>' % e(site.href("proposer/") + "?type=offre"))
    # Horaires adaptés
    adapted = [it for it in items if it.get("ohRamadan")]
    if adapted:
        parts.append('<section class="p-sec"><h2>Horaires adaptés pendant le Ramadan</h2><ul class="near">%s</ul></section>' % "".join(
            '<li><a href="%s">%s</a><span>%s</span></li>' % (e(site.href(it["_page"])), e(it["name"]), e(it["ohRamadan"])) for it in adapted))
    # Heures de rupture du jeûne
    if d0 and d1:
        rows = []
        day, k = d0, 1
        while day <= d1:
            m = sunset_paris(day)
            rows.append('<tr data-day="%s"><td>%d</td><td>%s %d %s</td><td><strong>%02d:%02d</strong></td></tr>' % (
                day.isoformat(), k, DAYS[day.weekday()].capitalize(), day.day, MONTHS[day.month - 1], m // 60, m % 60))
            day += dt.timedelta(days=1)
            k += 1
        parts.append('<section class="p-sec" id="iftar"><h2>Heure de rupture du jeûne à Paris</h2>'
                     '<div class="cmp-wrap"><table class="iftar"><thead><tr><th>Jour</th><th>Date</th><th>Coucher du soleil</th></tr></thead><tbody>%s</tbody></table></div>'
                     '<p class="hint">Calcul astronomique du coucher du soleil à Paris (48,86° N, 2,35° E) selon l’algorithme de la NOAA (administration américaine '
                     'des océans et de l’atmosphère). Les calendriers des mosquées peuvent différer d’une ou deux minutes, et l’heure du suhoor (fajr) dépend '
                     'de l’angle retenu (12°, 15° ou 18°). Référez-vous au calendrier de votre mosquée, par exemple celui de la '
                     '<a href="https://www.grandemosqueedeparis.fr/" target="_blank" rel="noopener">Grande Mosquée de Paris</a>.</p></section>' % "".join(rows))
    # Ouverts tard, groupes
    late = sorted(sel_items.get("ouverts-tard", []), key=lambda x: x["name"].lower())
    if late:
        parts.append('<section class="p-sec"><h2>Ouverts tard <small>%d</small></h2>%s%s</section>' % (
            len(late), cards(site, late[:9]), ('<p><a class="lnk" href="%s">Toute la sélection</a></p>' % e(site.href(sel_pages["ouverts-tard"]))) if "ouverts-tard" in sel_pages else ""))
    groups = [it for it in items if it.get("reservation") is True or fval(family_of(it).get("groupes")) is True or fval(family_of(it).get("grandesTables")) is True]
    parts.append('<section class="p-sec"><h2>Réservations de groupe</h2>')
    if groups:
        parts.append('<p class="hint">Restaurants qui prennent les réservations : pour un iftar en famille ou entre amis, appelez tôt.</p>' + cards(site, groups[:12]))
    else:
        parts.append('<p class="empty">Aucun restaurant n’indique encore accepter les réservations de groupe.</p>')
    parts.append('</section>')
    if ev.get("guide"):
        parts.append('<p><a class="btn" href="%s">Lire notre guide : où rompre le jeûne à Paris</a></p>' % e(site.href("guides/%s/" % ev["guide"])))
    return page(site, "ramadan/", "%s à Paris : iftar, suhoor, buffets et horaires | Tayyib" % ev.get("label", "Ramadan"),
                "Espace Ramadan : menus iftar et suhoor, buffets et offres des restaurants halal de Paris, restaurants ouverts tard et heure de rupture du jeûne.",
                "".join(parts), [("Tayyib", ""), ("Ramadan", "ramadan/")])


def transparence_page(site, all_items):
    count = Counter(it.get("halal") if it.get("halal") in LEVELS else "non_verifie" for it in all_items)
    lvls = "".join('<li><span class="lvl lvl-%s">%s</span><p>%s</p><small>%d %s</small></li>' % (
        lv, e(LEVEL_LONG[lv]), e(LEVEL_HELP[lv].replace("{body}", "")), count.get(lv, 0), "adresse" if count.get(lv, 0) == 1 else "adresses")
        for lv in LEVELS)
    body = tool_head("Transparence halal", "Comment Tayyib informe sur le halal",
                     "Plutôt qu’une simple mention « halal », chaque fiche dit ce qui est vérifié, ce qui est déclaré et ce qui ne l’est pas, avec la source de chaque information.") + """
<section class="p-sec"><h2>Six statuts, du plus sûr au moins sûr</h2><ul class="hi-list">{lvls}</ul></section>
<section class="p-sec"><h2>Le passeport halal de chaque fiche</h2>
<p>Quand l’information existe, la fiche précise : l’organisme de certification, le certificat et sa date de validité, le fournisseur de viande, les justificatifs vus, le périmètre (toute la carte ou certains produits), la présence de viande non halal ou d’alcool, l’usage d’alcool en cuisine, les précautions contre les contaminations croisées et la date de la dernière vérification. Chaque ligne indique sa source. Une information inconnue est affichée « non renseignée », jamais présentée comme confirmée.</p></section>
<section class="p-sec"><h2>Trois natures d’information</h2>
<dl class="passport"><div><dt>Vérifiée</dt><dd>Tayyib a vu le document (certificat, facture, attestation) et note la date de vérification.</dd></div>
<div><dt>Déclarative</dt><dd>Le restaurateur l’affirme, sur son site ou auprès de Tayyib, sans justificatif vérifié.</dd></div>
<div><dt>Communautaire</dt><dd>Signalée par des clients, par OpenStreetMap ou par un guide publié, dont le nom est cité.</dd></div></dl></section>
<section class="p-sec"><h2>Comment se passe une vérification</h2>
<ol class="steps"><li>Le restaurateur envoie son certificat ou les justificatifs de ses fournisseurs avec <a href="{send}">le formulaire</a> ou par e-mail.</li>
<li>Tayyib contrôle le nom et l’adresse de l’établissement, l’organisme qui délivre le certificat et sa date de validité ; pour les fournisseurs, les factures récentes et les attestations des abattoirs.</li>
<li>La fiche passe en « Certification vérifiée » ou « Justificatifs fournisseurs vérifiés », avec la date du contrôle.</li>
<li>Au bout de 12 mois, ou dès que le certificat arrive à échéance, le statut redevient « non vérifié » tant que les documents ne sont pas renouvelés.</li></ol></section>
<section class="p-sec"><h2>Un statut ne s’achète pas</h2>
<p>Aucun établissement ne peut payer pour obtenir un statut ou être mieux classé. La publicité et les dons n’ont aucun effet sur les statuts, les résultats de recherche, « On mange quoi ? » ou le comparateur. Tayyib n’est pas un organisme de certification : il rassemble, vérifie et cite des informations.</p></section>
<section class="p-sec"><h2>Une information est fausse ou dépassée ?</h2>
<p>Chaque fiche a un lien « Signaler une information incorrecte ou obsolète ». En cas d’informations contradictoires, la fiche passe en « vérification en cours » le temps de vérifier.</p>
<p><a class="btn btn-primary" href="{report}">Signaler une information</a> <a class="btn" href="{send}">Restaurateur : envoyer mes justificatifs</a></p></section>""".format(
        lvls=lvls, send=e(site.href("proposer/") + "?type=justificatifs"), report=e(site.href("proposer/") + "?type=erreur"))
    return page(site, "transparence/", "Transparence halal : certification, justificatifs, déclaration | Tayyib",
                "Comment Tayyib distingue certification vérifiée, justificatifs fournisseurs, déclaration du restaurateur, halal partiel et information non vérifiée.",
                body, [("Tayyib", ""), ("Transparence halal", "transparence/")])


def write_admin_report(path, html_, dist):
    """Rapport interne autonome : feuilles de style intégrées, aucun script, aucun lien vers des ressources du site."""
    css = ""
    for name in ("styles.css", "pages.css"):
        fp = os.path.join(dist, name)
        if os.path.exists(fp):
            with open(fp, encoding="utf-8") as f:
                css += f.read() + "\n"
    html_ = re.sub(r'<link rel="stylesheet"[^>]*>\n?', "", html_)
    html_ = re.sub(r"<script\b(?![^>]*application/ld\+json)[^>]*>.*?</script>\n?", "", html_, flags=re.S)
    html_ = html_.replace("</head>", "<style>%s</style>\n</head>" % css.replace("</", "<\\/"), 1)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html_)


def admin_page(site, all_items, changes, today=None):
    """Tableau de bord de suivi des données (non indexé) : ce qu'il faut revoir, et comment modifier."""
    today = today or dt.date.today()
    repo = os.environ.get("GITHUB_REPOSITORY", "azzougriwan-wq/tayyib")
    gh = "https://github.com/%s" % repo
    count = Counter(it.get("halal") for it in all_items)
    kinds = Counter(it.get("kind") or "restaurant" for it in all_items)

    def soon(it):
        out = []
        if it.get("halal") in VERIFIED and it.get("verifie"):
            try:
                left = (dt.date.fromisoformat(str(it["verifie"])) + dt.timedelta(days=365) - today).days
                if left <= 60:
                    out.append("vérification à renouveler dans %d jours" % left)
            except ValueError:
                pass
        until = fval((it.get("passport") or {}).get("certUntil"))
        if until:
            try:
                left = (dt.date.fromisoformat(str(until)) - today).days
                if left <= 60:
                    out.append("certificat valable encore %d jours" % left)
            except ValueError:
                pass
        if it.get("halalExpired"):
            out.append("vérification expirée : statut repassé en non vérifié")
        if it.get("halal") == "contradictoire":
            out.append("informations contradictoires à trancher")
        for o in it.get("offers") or []:
            if o.get("to"):
                try:
                    if (dt.date.fromisoformat(o["to"]) - today).days <= 7:
                        out.append("offre « %s » finit le %s" % (o.get("title", ""), short_date(o["to"])))
                except ValueError:
                    pass
        if it.get("dishes") and it.get("menuDate"):
            try:
                if (today - dt.date.fromisoformat(it["menuDate"])).days > 365:
                    out.append("carte relevée il y a plus d’un an")
            except ValueError:
                pass
        return out
    todo = [(it, soon(it)) for it in all_items]
    todo = [(it, w) for it, w in todo if w]
    stats = [("Adresses", len(all_items)), ("Restaurants", kinds.get("restaurant", 0)),
             ("Boucheries", kinds.get("boucherie", 0)), ("Boulangeries", kinds.get("boulangerie", 0)), ("Traiteurs", kinds.get("traiteur", 0)),
             ("Passeport renseigné", sum(1 for it in all_items if it.get("passport"))),
             ("Carte et prix", sum(1 for it in all_items if it.get("dishes"))),
             ("Infos famille", sum(1 for it in all_items if family_of(it))),
             ("Offres en cours", sum(len(it.get("offers") or []) for it in all_items)),
             ("Sans horaires", sum(1 for it in all_items if not it.get("oh"))),
             ("Sans adresse", sum(1 for it in all_items if not it.get("addr")))]
    stat_html = '<dl class="stats">%s</dl>' % "".join('<div><dt>%s</dt><dd>%d</dd></div>' % (e(a), n) for a, n in stats)
    lvl_html = '<dl class="stats">%s</dl>' % "".join('<div><dt><span class="lvl lvl-%s">%s</span></dt><dd>%d</dd></div>' % (
        lv, e(LEVEL[lv]), count.get(lv, 0)) for lv in LEVELS)
    todo_html = ('<ul class="alist">%s</ul>' % "".join('<li><a href="%s">%s</a><small>%s</small></li>' % (
        e(site.href(it["_page"])), e(it["name"]), e(" ; ".join(w))) for it, w in todo)) if todo else '<p class="empty">Rien à revoir.</p>'
    ch = changes.get("items", [])[:25]
    ch_html = ('<ul class="alist">%s</ul>' % "".join(change_line(c, {it["id"]: it for it in all_items}, site) for c in ch)) if ch else '<p class="empty">Aucun changement enregistré.</p>'
    body = tool_head("Administration", "Tableau de bord", "Suivi des données de Tayyib, mis à jour à chaque publication. Cette page n’est pas référencée par Google.") + """
<section class="p-sec"><h2>En chiffres</h2>{stats}</section>
<section class="p-sec"><h2>Statuts halal</h2>{lvls}</section>
<section class="p-sec"><h2>À revoir <small>{n}</small></h2>{todo}</section>
<section class="p-sec"><h2>Derniers changements</h2>{changes}</section>
<section class="p-sec"><h2>Modifier les données</h2>
<ul class="p-more">
<li><a href="{gh}/edit/main/data/overrides.json" target="_blank" rel="noopener">Fiches : statut halal, passeport, famille, carte et prix, offres (overrides.json)</a></li>
<li><a href="{gh}/edit/main/data/guides.json" target="_blank" rel="noopener">Guides et espace Ramadan : active = auto, on ou off (guides.json)</a></li>
<li><a href="{gh}/edit/main/data/plats.json" target="_blank" rel="noopener">Dictionnaire des plats et synonymes (plats.json)</a></li>
<li><a href="{gh}/commits/main/data/overrides.json" target="_blank" rel="noopener">Historique des modifications (qui, quoi, quand)</a></li>
<li><a href="{gh}/actions" target="_blank" rel="noopener">Publications et contrôles automatiques</a></li>
</ul>
<p class="hint">Chaque modification est contrôlée avant publication (scripts/check_data.py) : statut connu, date de vérification présente pour un statut vérifié, dates des offres et des certificats valides, source indiquée. Les signalements et les justificatifs arrivent par le formulaire « Proposer » ou par e-mail{contact}.</p></section>
<section class="p-sec"><h2>Statistiques de visite</h2><p>{analytics}</p></section>""".format(
        stats=stat_html, lvls=lvl_html, n=len(todo), todo=todo_html, changes=ch_html, gh=gh,
        contact=(" (%s)" % e(site.contact)) if site.contact else "",
        analytics=('<a href="https://%s.goatcounter.com" target="_blank" rel="noopener">Ouvrir les statistiques GoatCounter</a> : pages vues et utilisation des outils, sans cookie.' % e(site.analytics))
        if site.analytics else "Non activées. Renseignez goatcounterCode dans config.js pour suivre les visites et l’utilisation des outils, sans cookie (voir le README).")
    return page(site, "admin/", "Tableau de bord | Tayyib", "Suivi des données de Tayyib.", body, None, index=False)


def tools_section(site, sel_pages, events):
    cards_ = [("on-mange-quoi/", "dice", "On mange quoi ?", "Une idée selon vos envies"),
              ("budget/", "euro", "Selon mon budget", "Prix relevés et estimations distincts"),
              ("plats/", "search", "Chercher un plat", "Ramen, entrecôte, couscous…"),
              ("comparer/", "scale", "Comparer", "Jusqu’à 4 restaurants"),
              ("alertes/", "bell", "Mes alertes", "Nouvelles adresses et offres")]
    if "en-famille" in sel_pages:
        cards_.append((sel_pages["en-famille"], "family", "En famille", "Chaises hautes, jeux, menu enfant"))
    ram = (events or {}).get("ramadan")
    extra = ""
    if ram and event_active(ram) is not False:
        win = "" if event_active(ram) else ' data-window-from="%s" data-window-to="%s" hidden' % (e(ram.get("from", "")), e(ram.get("to", "")))
        extra = '<li%s><a class="tool-card tc-season" href="%s">%s<strong>Espace Ramadan</strong><small>Iftar, buffets, horaires</small></a></li>' % (
            win, e(site.href("ramadan/")), icon("moon"))
    return ('<section class="h-sec" aria-labelledby="h-tools"><div class="h-head"><div><p class="kicker">Trouver vite</p><h2 id="h-tools">Les outils</h2></div></div>'
            '<ul class="tool-cards">%s%s</ul></section>') % ("".join(
                '<li><a class="tool-card" href="%s">%s<strong>%s</strong><small>%s</small></a></li>' % (e(site.href(p)), icon(ic), e(t), e(sm))
                for p, ic, t, sm in cards_), extra)


def shops_section(site, kind_pages, photos):
    if not kind_pages:
        return ""
    tiles = "".join('<li><a class="tile t-street" href="%s">%s<span class="tile-txt"><strong>%s</strong><small>%s</small></span></a></li>' % (
        e(site.href(path)), img_tag(photos[k], 260, 180, "tile-img") if k in photos else "", e(KINDS[k][1].replace(" halal", "")), e(shop_count(n)))
        for k, (path, n) in kind_pages.items())
    return ('<section class="h-sec" aria-labelledby="h-shops"><div class="h-head"><div><p class="kicker">Commerces</p><h2 id="h-shops">Boucheries, boulangeries et traiteurs</h2></div></div>'
            '<p class="h-intro">Les commerces halal ont aussi leur passeport : certification, justificatifs ou simple déclaration, la fiche le dit.</p>'
            '<ul class="tiles t-street">%s</ul></section>') % tiles


# ---------------------------------------------------------------- recherche, hubs de navigation

def usearch_form(site, value="", hero=False, fid="u"):
    """Champ de recherche universelle (restaurant, plat, cuisine, lieu, budget, moment, commerce)."""
    return ('<form class="usearch%s" action="%s" method="get" role="search" data-usearch autocomplete="off">'
            '<label class="sr" for="%s-q">Rechercher un restaurant, un plat, une cuisine ou un lieu</label>'
            '<input id="%s-q" name="q" type="search" value="%s" placeholder="Couscous à Paris 19, japonais ce soir, boucherie à Saint-Denis…" enterkeyhint="search">'
            '<button class="btn btn-primary" type="submit">%s<span>Rechercher</span></button>'
            '<ul class="sg" id="%s-sg" role="listbox" aria-label="Suggestions" hidden></ul></form>') % (
        " usearch-hero" if hero else "", e(site.href("recherche/")), fid, fid, e(value), icon("search"), fid)


def norm_txt(x):
    x = unicodedata.normalize("NFD", str(x or "").lower().replace("œ", "oe").replace("æ", "ae"))
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in x if unicodedata.category(c) != "Mn")).strip()


def dish_hits(it, d):
    """Même règle que la recherche du site : carte, spécialités citées, étiquette cuisine d'OpenStreetMap."""
    forms = [norm_txt(f) for f in [d["label"]] + d.get("syn", []) + d.get("variants", [])]
    hit = lambda name: any((" %s " % f) in (" %s " % norm_txt(name)) for f in forms)
    out = [("carte", x["name"], x.get("price")) for x in it.get("dishes") or [] if hit(x.get("name"))]
    out += [("specialite", p_, None) for p_ in it.get("plats") or [] if hit(p_)]
    raw = [x.strip() for x in str(it.get("cuisineRaw") or "").lower().replace(",", ";").split(";")]
    out += [("osm", "cuisine=" + o, None) for o in d.get("osm", []) if o in raw]
    return out


MIN_DISH = 3


def dish_pages(site, items, cuisine_pages):
    """Une page par plat identifié chez au moins 3 adresses, sauf s'il a déjà sa page de cuisine (pas de doublon)."""
    plats = load_data_file("plats.json", {}).get("plats", {})
    cuisine_slugs = {p_.split("/")[1] for p_ in cuisine_pages.values()}
    cuisine_names = [norm_txt(CUISINES[c][1]) for c in cuisine_pages] + [norm_txt(CUISINES[c][2]) for c in cuisine_pages]
    pages = {}
    for key, d in plats.items():
        lab = norm_txt(d["label"])
        # Un plat qui a déjà sa page de cuisine (couscous, burger, pizza…) n'en reçoit pas une seconde
        if key in cuisine_slugs or slugify(d["label"]) in cuisine_slugs or any(
                n.startswith(lab) or lab.startswith(n.rstrip("s")) or (" " + lab) in (" " + n) for n in cuisine_names):
            continue
        hits = [(it, dish_hits(it, d)) for it in items]
        hits = [(it, h) for it, h in hits if h]
        if len(hits) < MIN_DISH:
            continue
        SRC = {"carte": "sur la carte", "specialite": "spécialité citée", "osm": "étiquette OpenStreetMap"}
        extra = {it["id"]: "Plat identifié : " + ", ".join("%s (%s)" % (n, SRC[k]) for k, n, _p in h[:2]) for it, h in hits}
        path = "plat/%s/" % key
        body = ('<header class="p-head"><p class="kicker">Par plat</p><h1>%s halal à Paris et en petite couronne</h1>'
                '<p class="p-lead">%s où ce plat est identifié dans une source : carte du restaurant, spécialité citée ou OpenStreetMap. '
                'Tayyib ne déduit jamais un plat du type de cuisine.</p></header>%s'
                '<p><a class="lnk" href="%s?q=%s">Affiner : lieu, budget, horaire</a></p>') % (
            e(d["label"]), e(count_txt(len(hits)).capitalize()), cards(site, [it for it, _h in hits], extra=lambda it: extra[it["id"]]),
            e(site.href("recherche/")), e(urllib.parse.quote(d["label"])))
        pages[path] = (page(site, path, "%s halal à Paris et en petite couronne (%d adresses) | Tayyib" % (d["label"], len(hits)),
                            "%s halal à Paris et en petite couronne : %s où le plat est identifié dans une source, avec adresse, horaires et information halal." % (
                                d["label"], count_txt(len(hits))),
                            body, [("Tayyib", ""), ("Découvrir", "decouvrir/"), (d["label"], path)], [list_ld(site, [it for it, _h in hits])]), len(hits))
    return pages


def recherche_page(site):
    body = tool_head("Recherche", "Rechercher", "Un plat, une cuisine, un lieu, un budget, un moment : écrivez comme vous parlez. Chaque critère compris s’affiche et peut être retiré.") + """
<form class="tool-form tf-search" id="rsearch" role="search" autocomplete="off" data-usearch>
  <label class="sr" for="r-q">Votre recherche</label>
  <input id="r-q" name="q" type="search" placeholder="Ex. : burger moins de 15 euros, marocain pour six personnes" enterkeyhint="search">
  <button class="btn btn-primary" type="submit">{search}<span>Rechercher</span></button>
  <ul class="sg" id="r-sg" role="listbox" aria-label="Suggestions" hidden></ul>
</form>
<div class="r-bar">
  <ul class="crit" id="rChips" aria-label="Critères compris"></ul>
  <div class="r-ctl">
    <label>Quand ?<select id="rWhen"><option value="">Peu importe</option><option value="now">Ouvert maintenant</option><option value="at">À une date et une heure…</option></select></label>
    <label class="sr" for="rWhenAt">Date et heure</label><input id="rWhenAt" type="datetime-local" hidden>
    <label>Rayon<select id="rRadius"><option value="0.5">500 m</option><option value="1">1 km</option><option value="1.5">1,5 km</option><option value="3">3 km</option><option value="5">5 km</option></select></label>
    <label>Trier par<select id="rSort"><option value="pertinence">Pertinence</option><option value="distance">Distance</option><option value="nom">Nom</option><option value="prix">Prix (si connu)</option><option value="fraicheur">Information la plus récente</option><option value="halal">Niveau de vérification halal</option></select></label>
    <button type="button" class="btn" id="rShare">{share}<span>Partager</span></button>
  </div>
</div>
<div id="rResults" class="tool-out" aria-live="polite"><p class="hint">Chargement…</p></div>
<section class="p-sec"><h2>Comment fonctionne la recherche</h2>
<p>Tayyib reconnaît les lieux (« Paris 19 », « Montreuil », « près de Gare de Lyon »), les plats, les cuisines, les budgets (« moins de 15 euros »), les moments (« ce soir », « dimanche midi ») et les critères (« sans alcool », « terrasse »). Un plat n’apparaît que s’il est identifié dans une source : les cuisines où il est courant sont proposées à part. Le tri par vérification halal suit l’ordre des statuts expliqué sur la page <a href="{transp}">Transparence</a> ; aucun classement ne dépend de la publicité ou des dons. Un lieu écrit (« près de… ») est situé avec le service public de géocodage de l’IGN.</p></section>""".format(
        search=icon("search"), share=icon("share"), transp=e(site.href("transparence/")))
    return page(site, "recherche/", "Rechercher un restaurant halal à Paris | Tayyib",
                "Recherchez un restaurant halal à Paris par plat, cuisine, lieu, budget ou horaire.",
                body, [("Tayyib", ""), ("Recherche", "recherche/")], index=False, tool="recherche")


OCCASIONS = [  # (libellé, sous-titre, lien, icône) — seulement des critères appuyés sur des données réelles
    ("Ce soir", "Ouverts à 20 h", "recherche/?q=ouvert+ce+soir", "clock"),
    ("Tard le soir", "Après 23 h", "sel:ouverts-tard", "moon"),
    ("En groupe", "Réservation possible", "recherche/?q=pour+8+personnes", "family"),
    ("Table gastronomique", "Pour une occasion", "sel:tables-gastronomiques", "star"),
    ("Le dimanche", "Ouverts le dimanche", "sel:dimanche", "sun"),
    ("En terrasse", "Aux beaux jours", "sel:terrasse", "sun"),
    ("Livraison", "Chez vous", "sel:livraison", "route"),
]


def occasions_html(site, sel_pages, events):
    out = []
    for label, sub, target, ic in OCCASIONS:
        if target.startswith("sel:"):
            if target[4:] not in sel_pages:
                continue
            href = site.href(sel_pages[target[4:]])
        else:
            href = site.href(target)
        out.append('<li><a class="tool-card" href="%s">%s<strong>%s</strong><small>%s</small></a></li>' % (e(href), icon(ic), e(label), e(sub)))
    ram = (events or {}).get("ramadan")
    if ram and event_active(ram) is not False:
        win = "" if event_active(ram) else ' data-window-from="%s" data-window-to="%s" hidden' % (e(ram.get("from", "")), e(ram.get("to", "")))
        out.append('<li%s><a class="tool-card tc-season" href="%s">%s<strong>Iftar et Ramadan</strong><small>Menus, horaires</small></a></li>' % (
            win, e(site.href("ramadan/")), icon("moon")))
    return '<ul class="tool-cards">%s</ul>' % "".join(out)


def shortcuts_html(site, sel_pages):
    sc = [("Autour de moi", "carte/?pres=1", "locate"), ("Ouverts maintenant", "carte/?ouvert=1", "clock"),
          ("Statuts halal", "transparence/", "star"), ("Petit budget", "budget/?t=0-15", "euro"),
          ("Sans alcool confirmé", "recherche/?q=sans+alcool", "heart"),
          ("En famille", sel_pages.get("en-famille") or "on-mange-quoi/", "family")]
    return '<ul class="shortcuts">%s</ul>' % "".join(
        '<li><a class="sc" href="%s">%s<span>%s</span></a></li>' % (e(site.href(h)), icon(ic), e(l)) for l, h, ic in sc)


def decouvrir_page(site, ctx, by_cuisine, by_loc, loc_name, sel_pages, sel_items, guides, events, kind_pages, photos):
    loc_pages, cuisine_pages = ctx["loc_pages"], ctx["cuisine_pages"]
    loc_count = {k: len(its) for (k, _n), its in by_loc.items()}
    plats = load_data_file("plats.json", {}).get("plats", {})
    dish_chips = "".join('<a class="chip" href="%s?q=%s">%s</a>' % (e(site.href("plats/")), e(urllib.parse.quote(d)), e(d)) for d in POPULAR_DISHES)
    fam_sorted = lambda fam: sorted([c for c in cuisine_pages if CUISINES[c][3] == fam], key=lambda c: slugify(CUISINES[c][1]))
    monde = [(CUISINES[c][1], site.href(cuisine_pages[c]), len(by_cuisine[c])) for c in fam_sorted("monde")]
    classiques = [(CUISINES[c][1], site.href(cuisine_pages[c]), len(by_cuisine[c])) for c in fam_sorted("classique")]
    budgets = "".join('<a class="chip" href="%s?t=%s">%s</a>' % (e(site.href("budget/")), v, e(l)) for v, l in BUDGETS)
    sels = [(s[1], site.href(sel_pages[s[0]]), len(sel_items[s[0]])) for s in SELECTIONS if s[0] in sel_pages]
    paris = sorted([k for k in loc_pages if k.startswith("paris-")], key=paris_sort)
    villes = sorted([k for k in loc_pages if not k.startswith("paris-")], key=lambda k: slugify(loc_name[k]))
    shops = [(KINDS[k][1], site.href(path), shop_count(n)) for k, (path, n) in (kind_pages or {}).items()]
    all_restaurants = {it["id"]: it for its in by_loc.values() for it in its}
    body = tool_head("Découvrir", "Découvrir", "Par cuisine, quartier et budget. Vérifiez le statut halal et la disponibilité des informations avant de choisir.") + \
        usearch_form(site, fid="d") + coverage_html(site, list(all_restaurants.values())) + """
<section class="p-sec" aria-labelledby="d-plats"><h2 id="d-plats">Par plat</h2><p class="chips">{dish_chips}</p>
<p><a class="lnk" href="{plats}">Chercher un autre plat</a> · {nplats} plats reconnus, avec leurs synonymes</p></section>
<section class="p-sec" aria-labelledby="d-monde"><h2 id="d-monde">Cuisines du monde</h2>{monde}</section>
<section class="p-sec" aria-labelledby="d-cl"><h2 id="d-cl">Les classiques</h2>{classiques}</section>
<section class="p-sec" aria-labelledby="d-bud"><h2 id="d-bud">Par budget</h2><p class="chips">{budgets}</p>
<p class="hint">Prix moyens vérifiés, menus en cours et fourchettes estimées sont toujours séparés.</p></section>
<section class="p-sec" aria-labelledby="d-fam"><h2 id="d-fam">En famille</h2>
<p>Chaises hautes, menu enfant, table à langer, accès poussette, espace de jeux, grandes tables, parking, ambiance calme, réservation de groupe, accessibilité : chaque équipement se choisit séparément.</p>
<p class="chips"><a class="chip" href="{omq}">Choisir mes équipements dans « On mange quoi ? »</a>{fam_sel}</p></section>
<section class="p-sec" aria-labelledby="d-occ"><h2 id="d-occ">Selon l’occasion</h2>{occasions}</section>
<section class="p-sec" aria-labelledby="d-sel"><h2 id="d-sel">Sélections</h2>{sels}</section>
<section class="p-sec" aria-labelledby="d-gui"><h2 id="d-gui">Guides</h2>{guides}<p><a class="lnk" href="{guides_href}">Tous les guides</a></p></section>
{shops}
<section class="p-sec" aria-labelledby="d-paris"><h2 id="d-paris">Paris, par arrondissement</h2>{paris}</section>
<section class="p-sec" aria-labelledby="d-pc"><h2 id="d-pc">Petite couronne</h2>{villes}</section>""".format(
        dish_chips=dish_chips, plats=e(site.href("plats/")), nplats=len(plats), monde=text_links(monde), classiques=text_links(classiques),
        budgets=budgets, omq=e(site.href("on-mange-quoi/")),
        fam_sel=('<a class="chip" href="%s">Restaurants avec des équipements renseignés</a>' % e(site.href(sel_pages["en-famille"]))) if "en-famille" in sel_pages else "",
        occasions=occasions_html(site, sel_pages, events), sels=text_links(sels),
        guides=guide_cards(site, list(guides)[:3], photos), guides_href=e(site.href("guides/")),
        shops=('<section class="p-sec" aria-labelledby="d-shops"><h2 id="d-shops">Boucheries, boulangeries et traiteurs</h2>%s</section>' % text_links(shops)) if shops else "",
        paris=text_links([(loc_name[k], site.href(loc_pages[k]), loc_count.get(k, 0)) for k in paris]),
        villes=text_links([(loc_name[k], site.href(loc_pages[k]), loc_count.get(k, 0)) for k in villes]))
    return page(site, "decouvrir/", "Découvrir les restaurants halal de Paris : plats, cuisines, budgets, occasions | Tayyib",
                "Trouvez un restaurant halal à Paris par plat, cuisine du monde, budget, occasion ou quartier, et des équipements pour les familles.",
                body, [("Tayyib", ""), ("Découvrir", "decouvrir/")], tool="decouvrir")


def favoris_page(site):
    body = tool_head("Favoris", "Mes favoris", "Vos adresses enregistrées, rangées en collections, à comparer ou à partager. Tout reste sur cet appareil.") + """
<div class="fav-top">
  <div class="chips" id="favTabs" role="tablist" aria-label="Collections"></div>
  <div class="tf-acts">
    <a class="btn" href="{cmp}">{scale}<span>Comparateur <span id="favCmpN"></span></span></a>
    <button type="button" class="btn" id="favShare">{share}<span>Partager</span></button>
    <button type="button" class="btn" id="favExport">{dl}<span>Exporter</span></button>
    <label class="btn" for="favImport">{plus}<span>Importer</span></label><input type="file" id="favImport" accept="application/json,.json" class="sr">
  </div>
</div>
<form class="tool-form tf-search" id="favNew"><label class="sr" for="favNewName">Nom de la nouvelle collection</label>
  <input id="favNewName" name="name" maxlength="40" placeholder="Nouvelle collection (ex. : Près du travail)"><button class="btn" type="submit">{plus}<span>Créer</span></button></form>
<p class="chips" id="favSuggest"></p>
<div id="favShared" class="tool-out"></div>
<div id="favList" class="tool-out" aria-live="polite"><p class="hint">Chargement…</p></div>
<section class="p-sec"><h2>Bon à savoir</h2><p>Les favoris, collections et la liste à comparer sont enregistrés dans ce navigateur seulement. Exportez-les pour les retrouver sur un autre appareil ; l’import vérifie le fichier avant de l’ajouter, sans rien effacer.</p></section>""".format(
        cmp=e(site.href("comparer/")), scale=icon("scale"), share=icon("share"), dl=icon("download"), plus=icon("plus"))
    return page(site, "favoris/", "Mes favoris | Tayyib", "Vos restaurants halal favoris, en collections.", body,
                [("Tayyib", ""), ("Favoris", "favoris/")], index=False, tool="favoris")


def reglages_page(site, cuisine_pages):
    privacy = ""
    if site.ads_client or site.analytics:
        privacy = '<section class="p-sec" aria-labelledby="h-priv"><h2 id="h-priv">Publicité et statistiques</h2>'
        if site.ads_client:
            privacy += '<p>Publicité Google : chargée seulement si vous l’acceptez. <button type="button" class="btn" data-consent-open>Gérer les cookies</button></p>'
        if site.analytics:
            privacy += ('<p>Statistiques de visite GoatCounter, sans cookie ni identifiant.</p>'
                        '<label class="chip wrap"><input type="checkbox" id="noCount"><span>Ne pas compter mes visites</span></label>')
        privacy += '</section>'
    budgets = "".join('<option value="%s">%s</option>' % (v, e(l)) for v, l in BUDGETS)
    cuis = "".join('<label class="chip"><input type="checkbox" name="cuisines" value="%s"><span>%s</span></label>' % (e(c), e(CUISINES[c][1]))
                   for c in sorted(cuisine_pages, key=lambda c: slugify(CUISINES[c][1])))
    fam = "".join('<label class="chip"><input type="checkbox" name="fam" value="%s"><span>%s</span></label>' % (k, e("Ambiance calme" if k == "calme" else l)) for k, l in FAMILY)
    body = tool_head("Réglages", "Mes préférences", "Enregistrées sur cet appareil, elles préremplissent les recherches. Vous pouvez toujours les changer pour une recherche.") + """
<form class="tool-form" id="prefs">
  <div class="tf-grid">
    <label>Budget habituel par personne<select name="budget"><option value="">Aucun</option>{budgets}</select></label>
    <label>Exigence halal<select name="halal"><option value="all">Toutes les adresses</option><option value="declared">Déclaré par le restaurateur ou vérifié</option><option value="verified">Vérifié par Tayyib uniquement</option></select></label>
    <label>Rayon de recherche<select name="radius"><option value="0.5">500 m</option><option value="1">1 km</option><option value="2">2 km</option><option value="5">5 km</option></select></label>
    <label>Apparence<select name="theme"><option value="auto">Comme l’appareil</option><option value="light">Clair</option><option value="dark">Sombre</option></select></label>
  </div>
  <fieldset class="tf-checks"><legend>Alcool</legend><label class="chip"><input type="checkbox" name="noalc"><span>Je préfère les adresses sans alcool confirmé</span></label></fieldset>
  <fieldset class="tf-checks"><legend>Besoins des familles</legend>{fam}</fieldset>
  <details class="tf-adv"><summary>Cuisines favorites</summary><fieldset class="tf-checks"><legend class="sr">Cuisines favorites</legend>{cuis}</fieldset></details>
  <p class="field-err" id="prefsMsg" role="status"></p>
  <div class="tf-acts"><button class="btn btn-primary" type="submit">Enregistrer</button><button class="btn" type="button" id="prefsReset">Réinitialiser</button></div>
</form>
<section class="p-sec" aria-labelledby="h-data"><h2 id="h-data">Mes données</h2><p>Favoris, collections, comparaison, historique de recherche, préférences et réglages des nouveautés restent dans ce navigateur. Rien n’est envoyé à Tayyib.</p>
<p id="storeState" role="status">État de l’enregistrement : vérification…</p>
<label class="chip wrap"><input type="checkbox" id="noStore"><span>Ne rien enregistrer sur cet appareil (efface les données existantes)</span></label>
<p><button type="button" class="btn" id="wipeAll">Effacer toutes mes données sur cet appareil</button></p></section>{privacy}""".format(budgets=budgets, cuis=cuis, fam=fam, privacy=privacy)
    return page(site, "reglages/", "Réglages | Tayyib", "Vos préférences de recherche sur Tayyib.", body,
                [("Tayyib", ""), ("Plus", "plus/"), ("Réglages", "reglages/")], index=False, tool="reglages")


def plus_page(site, kind_pages):
    groups = [
        ("Suivre", [("nouveautes/", "bell", "Mes nouveautés", "Nouvelles adresses, statuts, offres")]),
        ("Commerces halal", [(path, "pin", KINDS[k][1], shop_count(n)) for k, (path, n) in (kind_pages or {}).items()]),
        ("Comprendre", [("transparence/", "star", "Transparence halal", "Comment Tayyib vérifie"),
                        ("guides/", "list", "Guides", "Où manger, selon les quartiers")]),
        ("Participer", [("proposer/", "plus", "Contribuer", "Ajouter, signaler, compléter une fiche")]),
        ("Mon appareil", [("reglages/", "sliders", "Réglages", "Préférences, apparence, mes données")]),
        ("Informations", [("mentions-legales.html", "globe", "Mentions légales", ""), ("confidentialite.html", "globe", "Confidentialité", "")]),
    ]
    out = []
    for title, links in groups:
        if not links:
            continue
        out.append('<section class="p-sec"><h2>%s</h2><ul class="tool-cards">%s</ul></section>' % (e(title), "".join(
            '<li><a class="tool-card" href="%s">%s<strong>%s</strong>%s</a></li>' % (e(site.href(h)), icon(ic), e(l), ('<small>%s</small>' % e(sub)) if sub else "")
            for h, ic, l, sub in links)))
    if site.donate:
        out.append(donate_box(site))
    body = tool_head("Plus", "Plus", "Nouveautés, commerces, transparence, contribution et réglages.") + "".join(out)
    return page(site, "plus/", "Plus : nouveautés, commerces halal, transparence | Tayyib",
                "Nouveautés, boucheries, boulangeries et traiteurs halal, transparence halal, contribution et réglages.",
                body, [("Tayyib", ""), ("Plus", "plus/")])


# ---------------------------------------------------------------- assemblage

def build(dist, site_url, geo_enabled, budget, cache_path, verification, admin_out=None):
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
    PHOTOS.update(dist=dist, base=site.base, fetch=geo_enabled or os.environ.get("TAYYIB_PHOTOS") == "1")
    try:
        with open(os.path.join(dist, "config.js"), encoding="utf-8") as f:
            cfg = f.read()
        grab = lambda k: (re.search(r"%s:\s*'([^']*)'" % k, cfg) or [None, ""])[1]
        site.ads_client = grab("adsenseClient") if grab("adsenseClient").startswith("ca-pub-") else ""
        site.ads_slot = grab("listSlot")
        site.contact = grab("contactEmail") if "@" in grab("contactEmail") else ""
        site.form = grab("suggestFormUrl") if grab("suggestFormUrl").startswith("http") else ""
        site.analytics = grab("goatcounterCode") if re.fullmatch(r"[a-z0-9-]{2,40}", grab("goatcounterCode") or "") else ""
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
    # Titres uniques : l'adresse, sinon un numéro d'ordre, distingue les homonymes d'une même ville
    groups = defaultdict(list)
    for it in items:
        if it["_dup"]:
            groups[(it["name"].lower(), it["_loc"][0] if it["_loc"] else it["dep"])].append(it)
    for its in groups.values():
        n = 0
        for it in sorted(its, key=lambda x: x["id"]):
            if it.get("addr") and sum(1 for o in its if o.get("addr") == it["addr"]) == 1:
                it["_suffix"] = it["addr"]
            else:
                n += 1
                it["_suffix"] = "adresse %d" % n

    # Adresses des fiches : nom + lieu, stables d'une semaine à l'autre
    taken = set()
    for it in sorted(items, key=lambda x: x["id"]):
        where = it["_loc"][0] if it["_loc"] else DEP_SLUG[it["dep"]]
        base = "%s-%s" % (slugify(it["name"]), where)
        slug = base if base not in taken else "%s-%s" % (base, slugify(it["id"]))
        taken.add(slug)
        it["_page"] = "restaurant/%s/" % slug

    all_items = items
    shops = [it for it in all_items if it.get("kind") in KINDS]
    items = [it for it in all_items if it.get("kind") not in KINDS]  # restaurants : villes, cuisines, sélections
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

    # Fiches (restaurants et commerces)
    for it in all_items:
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
        if key == "100-halal":
            # Regroupé par nature de l'information : jamais présenté comme une garantie
            for nat, title in (("verifie", "Vérifié par Tayyib"), ("declare", "Déclaré par le restaurateur"),
                               ("communautaire", "Selon OpenStreetMap (communautaire, non vérifié)")):
                sub_its = [it for it in its if halal_rules.all_halal(it) == nat]
                if sub_its:
                    sections.append('<section class="p-sec"><h2>%s <small>%d</small></h2>%s</section>' % (e(title), len(sub_its), cards(site, sub_its)))
        else:
            for dep in DEPS:
                sub_its = [it for it in its if it["dep"] == dep]
                if sub_its:
                    sections.append('<section class="p-sec"><h2>%s <small>%d</small></h2>%s</section>' % (
                        e(DEP_NAME[dep]), len(sub_its), cards(site, sub_its, extra=family_line if key == "en-famille" else None)))
        others = [(s[1], site.href(sel_pages[s[0]]), len(sel_items[s[0]])) for s in SELECTIONS if s[0] in sel_pages and s[0] != key]
        body = ('<header class="p-head"><h1>%s à Paris et en petite couronne</h1><p class="p-lead">%s. %s</p></header>%s'
                '<nav class="p-sec" aria-label="Autres sélections"><h2>Autres sélections</h2>%s</nav>') % (
            e(label), e(count_txt(len(its))), e(SEL_INTRO.get(key, "D’après les informations OpenStreetMap mises à jour chaque semaine. Pensez à vérifier avant de vous déplacer.")),
            "".join(sections), link_grid(others))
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
    by_id = {it["id"]: it for it in all_items}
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

    # Commerces : boucheries, boulangeries, traiteurs
    kind_pages = {}
    for k, (slug, title, _one) in KINDS.items():
        its = [it for it in shops if it["kind"] == k]
        path = "halal/%s/" % slug
        kind_pages[k] = (path, len(its))
        if not its:
            # Rubrique toujours accessible : état vide utile, non indexé tant qu'il n'y a rien
            body = ('<header class="p-head"><p class="kicker">Commerces</p><h1>%s à Paris et en petite couronne</h1></header>'
                    '<div class="empty"><p><strong>Aucune adresse n’est encore référencée.</strong> Tayyib n’invente pas d’adresse : '
                    'la liste se remplit avec OpenStreetMap et vos contributions, vérifiées avant publication.</p>'
                    '<p><a class="btn btn-primary" href="%s">Proposer une adresse</a> <a class="btn" href="%s">Voir les restaurants</a></p></div>') % (
                e(title), e(site.href("proposer/") + "?type=ajout"), e(site.href("carte/")))
            files[path] = page(site, path, "%s à Paris et en petite couronne | Tayyib" % title,
                               "%s à Paris et en petite couronne : aucune adresse pour l’instant." % title,
                               body, [("Tayyib", ""), ("Commerces", "halal/"), (title.replace(" halal", ""), path)], index=False)
            continue
        secs = "".join('<section class="p-sec"><h2>%s <small>%d</small></h2>%s</section>' % (
            e(DEP_NAME[d]), len([x for x in its if x["dep"] == d]), cards(site, [x for x in its if x["dep"] == d]))
            for d in DEPS if any(x["dep"] == d for x in its))
        body = ('<header class="p-head"><p class="kicker">Commerces</p><h1>%s à Paris et en petite couronne</h1><p class="p-lead">%d adresses. '
                'Chaque fiche indique le niveau de transparence halal : certification vérifiée, justificatifs, déclaration ou information non vérifiée.</p></header>%s') % (
            e(title), len(its), secs)
        files[path] = page(site, path, "%s à Paris et en petite couronne | Tayyib" % title,
                           "%s à Paris, dans le 92, le 93 et le 94 : %d adresses avec horaires et transparence halal." % (title, len(its)),
                           body, [("Tayyib", ""), ("Commerces", "halal/"), (title.replace(" halal", ""), path)], [list_ld(site, its)])
        sitemap.append((path, True))

    # Transparence halal, outils, espace Ramadan, nouveautés, tableau de bord
    files["transparence/"] = transparence_page(site, all_items)
    sitemap.append(("transparence/", True))
    events = gdata.get("events", {})
    write_meta(dist, cuisine_pages, events)
    files["on-mange-quoi/"] = eat_page(site, cuisine_pages, by_cuisine)
    files["budget/"] = budget_page(site)
    files["plats/"] = plats_page(site)
    files["comparer/"] = compare_page(site)
    files["alertes/"] = alerts_page(site)
    files["recherche/"] = recherche_page(site)
    files["favoris/"] = favoris_page(site)
    files["reglages/"] = reglages_page(site, cuisine_pages)
    files["plus/"] = plus_page(site, kind_pages)
    files["decouvrir/"] = decouvrir_page(site, ctx, by_cuisine, by_loc, loc_name, sel_pages, sel_items, guides, events, kind_pages, photos)
    sitemap += [("decouvrir/", True), ("plus/", True)]
    for path, (html_, _n) in dish_pages(site, items, cuisine_pages).items():
        files[path] = html_
        sitemap.append((path, True))
    sitemap += [("on-mange-quoi/", True), ("budget/", True), ("plats/", True)]
    if events.get("ramadan"):
        files["ramadan/"] = ramadan_page(site, events["ramadan"], items, sel_items, sel_pages)
        sitemap.append(("ramadan/", event_active(events["ramadan"]) is not False))
    changes = load_changes(dist)
    files["nouveautes/"] = nouveautes_page(site, changes, by_id)
    files["nouveautes/feed.xml"] = feed_xml(site, changes, by_id)
    sitemap.append(("nouveautes/", True))
    # Tableau de bord interne : JAMAIS dans dist (le site publié est public, même en noindex).
    # Écrit à part (--admin-out), autonome, à ouvrir en local. Pas d’artefact CI : ceux d’un dépôt public sont lisibles par tous.
    if admin_out:
        write_admin_report(admin_out, admin_page(site, all_items, changes), dist)

    # Proposer un restaurant
    files["proposer/"] = proposer_page(site)
    sitemap.append(("proposer/", True))

    # Page d'accueil
    files[""] = home_page(site, items, ctx, by_cuisine, by_loc, loc_name, sel_pages, sel_items, photos, dist,
                          guides, events, kind_pages)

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
    for it in all_items:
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
    ap.add_argument("--admin-out", default=os.path.join(ROOT, "build", "admin.html"),
                    help="tableau de bord interne, écrit HORS du site publié ('' pour ne pas le produire)")
    ap.add_argument("--site", help="adresse publique (par défaut : celle écrite dans dist/config.js)")
    ap.add_argument("--no-geocode", action="store_true", help="n'interroge pas les services de géocodage")
    ap.add_argument("--budget", type=int, default=800, help="nombre maximal de lieux à géocoder")
    ap.add_argument("--cache", default=os.path.join(ROOT, "data", "geo_cache.json"))
    a = ap.parse_args()
    build(a.dist, a.site or site_url_from(a.dist), not a.no_geocode, a.budget, a.cache,
          os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip(), admin_out=a.admin_out or None)


if __name__ == "__main__":
    main()
