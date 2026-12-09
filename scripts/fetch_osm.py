#!/usr/bin/env python3
"""Récupère les restaurants halal de Paris et de la petite couronne depuis OpenStreetMap.

Exécuté chaque semaine par GitHub Actions. Aucune dépendance externe.

Usage :
  python3 scripts/fetch_osm.py --out www/data/restaurants.json --overrides data/overrides.json
  python3 scripts/fetch_osm.py --fixture tests/fixture_overpass.json --out /tmp/test.json
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

DEPARTEMENTS = ["75", "92", "93", "94"]

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

USER_AGENT = "Tayyib/1.0 (annuaire de restaurants halal; https://github.com/%s)" % os.environ.get(
    "GITHUB_REPOSITORY", "tayyib"
)

QUERY = """[out:json][timeout:180];
(
  area["boundary"="administrative"]["admin_level"="6"]["ref:INSEE"="{dep}"];
  area["boundary"="administrative"]["admin_level"="6"]["ref"="{dep}"];
  {extra}
)->.dep;
(
  nwr(area.dep)["amenity"~"^(restaurant|fast_food|cafe|food_court|ice_cream)$"]["diet:halal"~"^(yes|only|limited)$"];
  nwr(area.dep)["amenity"~"^(restaurant|fast_food|cafe)$"]["halal"~"^(yes|only)$"];
  nwr(area.dep)["shop"~"^(butcher|bakery|pastry|confectionery|deli|caterer)$"]["diet:halal"~"^(yes|only|limited)$"];
  nwr(area.dep)["shop"~"^(butcher|bakery|pastry|deli)$"]["halal"~"^(yes|only)$"];
  nwr(area.dep)["shop"="butcher"]["butcher"="halal"];
  nwr(area.dep)["craft"="caterer"]["diet:halal"~"^(yes|only|limited)$"];
  nwr(area.dep)["amenity"~"^(restaurant|fast_food)$"]["cuisine"~"(^|;)halal(;|$)"];
);
out center tags;
"""

# Paris est à la fois commune et département : on ajoute la commune par sécurité.
EXTRA_AREA = {"75": 'area["boundary"="administrative"]["ref:INSEE"="75056"];'}

# Valeurs OSM « cuisine » -> catégories de l'appli. Deux familles, cumulables pour un même restaurant :
#  - les cuisines par pays (une valeur trop vague pour désigner un pays, comme « oriental », reste dans « autre ») ;
#  - les catégories classiques, par type de plat (pizza, burger, pâtes, sushis…).
# Un italien qui sert des pizzas sera ainsi à la fois « italienne » et « pizza ».
CUISINE_MAP = {
    # Afrique du Nord
    "marocaine": ["moroccan", "berber"],
    "algerienne": ["algerian", "algérienne", "algerienne"],
    "tunisienne": ["tunisian", "tunesian"],
    "egyptienne": ["egyptian"],
    # Proche et Moyen-Orient
    "libanaise": ["lebanese"],
    "syrienne": ["syrian"],
    "palestinienne": ["palestinian", "jordanian"],
    "irakienne": ["iraqi"],
    "yemenite": ["yemeni", "saudi"],
    "turque": ["turkish", "anatolian"],
    "kurde": ["kurdish"],
    "iranienne": ["iranian", "persian"],
    "afghane": ["afghan"],
    # Asie du Sud
    "indienne": ["indian", "tandoori", "curry", "biryani"],
    "pakistanaise": ["pakistani", "pakistanese"],
    "bangladaise": ["bangladeshi"],
    "srilankaise": ["sri_lankan"],
    "nepalaise": ["nepalese", "tibetan"],
    # Asie de l'Est et du Sud-Est
    "chinoise": ["chinese", "dim_sum", "dumplings", "uyghur", "cantonese", "sichuan"],
    "japonaise": ["japanese", "sushi", "ramen"],
    "coreenne": ["korean"],
    "thai": ["thai"],
    "vietnamienne": ["vietnamese", "pho"],
    "asiatique": ["asian", "indonesian", "malaysian", "noodle", "wok", "cambodian"],
    # Afrique subsaharienne, océan Indien, Antilles
    "senegalaise": ["senegalese"],
    "ivoirienne": ["ivorian"],
    "malienne": ["malian"],
    "ethiopienne": ["ethiopian", "eritrean"],
    "comorienne": ["comorian"],
    "africaine": ["african", "west_african", "cameroonian", "congolese", "somali", "guinean", "equatorian"],
    "mauricienne": ["mauritian"],
    "antillaise": ["caribbean", "guadeloupean", "martinican", "creole"],
    # Europe et Amériques
    "francaise": ["french", "regional", "brasserie", "bistro", "crepe", "crepes", "galette"],
    "italienne": ["italian", "pasta"],
    "caucasienne": ["caucasian", "georgian", "uzbek", "central_asian"],
    "americaine": ["american", "diner"],
    "mexicaine": ["mexican", "tex-mex"],
}
DISH_MAP = {
    "pizza": ["pizza"],
    "burger": ["burger", "hamburger", "smash_burger"],
    "poulet": ["chicken", "fried_chicken", "wings", "rotisserie", "rotisserie_chicken", "crousty"],
    "kebab": ["kebab", "doner", "döner", "gyros", "shawarma"],
    "tacos": ["tacos", "french_tacos", "burrito"],
    "sandwich": ["sandwich", "bagel", "panini", "sub", "wrap", "bánh_mì", "baguette"],
    "pates": ["pasta"],
    "sushi": ["sushi"],
    "grillades": ["grill", "barbecue", "bbq", "steak_house", "meat", "brazilian"],
    "couscous": ["couscous", "north_african", "maghreb", "maghrebi"],
    "brunch": ["brunch", "breakfast"],
    "crepes": ["crepe", "crepes", "galette", "pancake"],
    "salades": ["salad", "healthy", "poke", "poke_bowl", "bowl"],
    "poisson": ["seafood", "fish", "fish_and_chips", "friture"],
    "desserts": ["dessert", "cake", "pastry", "waffle", "waffles", "cookies", "donut", "chocolate", "oriental_pastry"],
    "glaces": ["ice_cream", "frozen_yogurt"],
    "salon_the": ["tea", "coffee_shop", "bubble_tea", "juice"],
}
CUISINE_LOOKUP = {}
for _m in (CUISINE_MAP, DISH_MAP):
    for _k, _vals in _m.items():
        for _v in _vals:
            CUISINE_LOOKUP.setdefault(_v, []).append(_k)

# Type de lieu : restaurants et commerces halal
KIND_OF_SHOP = {"butcher": "boucherie", "bakery": "boulangerie", "pastry": "boulangerie", "confectionery": "boulangerie",
                "deli": "traiteur", "caterer": "traiteur"}

# Transparence halal. Niveaux vérifiés par Tayyib (dans data/overrides.json, avec la date « verifie ») :
#   certification (certificat d'un organisme vu par Tayyib), fournisseurs (justificatifs des fournisseurs vus),
# niveaux déclaratifs : declare (le restaurateur l'affirme), partiel (certains produits seulement),
# non_verifie (signalé par des contributeurs ou un guide, sans vérification)
# et contradictoire (informations contradictoires signalées, vérification en cours).
# Une vérification de plus de 12 mois, ou un certificat arrivé à échéance, n'est plus affichée comme vérifiée.
# Aucun statut ne s'achète : seul un justificatif vu par Tayyib fait passer un lieu en « vérifié ».
LEVELS = ["certification", "fournisseurs", "declare", "partiel", "non_verifie", "contradictoire"]
VERIFIED = ("certification", "fournisseurs")
VERIFY_DAYS = 365


def effective_level(it, today=None):
    today = today or dt.date.today()
    level = it.get("halal")
    if level not in LEVELS:
        level = "non_verifie"
    if level in VERIFIED:
        try:
            when = dt.date.fromisoformat(str(it.get("verifie")))
        except ValueError:
            when = None
        until = None
        if level == "certification":
            try:
                until = dt.date.fromisoformat(str(field_value((it.get("passport") or {}).get("certUntil"))))
            except ValueError:
                until = None
        if when is None or (today - when).days > VERIFY_DAYS or (until is not None and until < today):
            it = dict(it, halalExpired=it.get("verifie") or True)
            level = "non_verifie"
    return dict(it, halal=level)


def field_value(x):
    """Un champ du passeport ou de la fiche famille : valeur simple ou {"v": …, "src": …, "by": …, "date": …}."""
    return x.get("v") if isinstance(x, dict) else x


# Fiche famille : critères (OpenStreetMap quand la donnée existe, sinon data/overrides.json)
FAMILY_KEYS = ["chaiseHaute", "menuEnfant", "poussette", "tableLanger", "jeux", "grandesTables", "parking",
               "groupes", "pmr", "calme"]
FAMILY_OSM = {"chaiseHaute": "highchair", "jeux": "kids_area", "tableLanger": "changing_table"}


def family_of(tags):
    fam = {}
    for key, tag in FAMILY_OSM.items():
        v = yes_no(tags.get(tag))
        if v is not None:
            fam[key] = {"v": v, "by": "osm"}
    w = (tags.get("wheelchair") or "").lower()
    if w in ("yes", "limited", "no"):
        fam["pmr"] = {"v": True if w == "yes" else (False if w == "no" else "partiel"), "by": "osm"}
    return fam or None


CERT_KEYS = ["diet:halal:certification", "halal:certification", "certification:halal", "halal:certified_by"]


def yes_no(value):
    if value is None:
        return None
    v = str(value).strip().lower()
    if v in ("yes", "only", "true", "1", "required", "recommended"):
        return True
    if v in ("no", "false", "0", "none"):
        return False
    return None


def first(tags, *keys):
    for k in keys:
        v = tags.get(k)
        if v:
            return v.strip()
    return None


def cuisines_of(tags, amenity):
    raw = (tags.get("cuisine") or "").lower().replace(" ", "_")
    cats = []
    for part in [p for p in raw.split(";") if p]:
        for cat in CUISINE_LOOKUP.get(part, []):
            if cat not in cats:
                cats.append(cat)
    if not cats:
        if amenity == "ice_cream":
            cats = ["glaces"]
        elif amenity == "cafe":
            cats = ["salon_the"]
        else:
            cats = ["autre"]
    return cats


def alcohol_of(tags):
    explicit = yes_no(first(tags, "alcohol", "drink:alcohol"))
    if explicit is not None:
        return explicit
    for k in ("drink:beer", "drink:wine", "drink:spirits", "bar"):
        if yes_no(tags.get(k)) is True:
            return True
    return None


def price_of(tags, amenity):
    """Fourchette par personne. Les fast-foods et cafés sont estimés à moins de 15 €."""
    explicit = first(tags, "price_range", "price:range")
    if explicit:
        e = explicit.strip()
        if e in ("€", "$", "1", "cheap", "low"):
            return "lt15", False
        if e in ("€€", "$$", "2", "medium", "moderate"):
            return "15-30", False
        if e in ("€€€", "€€€€", "$$$", "3", "4", "expensive", "high"):
            return "gt30", False
    if amenity in ("fast_food", "cafe", "ice_cream", "food_court"):
        return "lt15", True
    return None, False


def convert(el, dep):
    tags = el.get("tags") or {}
    name = (tags.get("name") or "").strip()
    if not name:
        return None
    if el["type"] == "node":
        lat, lon = el.get("lat"), el.get("lon")
    else:
        c = el.get("center") or {}
        lat, lon = c.get("lat"), c.get("lon")
    if lat is None or lon is None:
        return None

    shop = tags.get("shop") or ("caterer" if tags.get("craft") == "caterer" else None)
    kind = KIND_OF_SHOP.get(shop) if shop and not tags.get("amenity") else "restaurant"
    amenity = tags.get("amenity") or shop or "restaurant"
    street = " ".join(x for x in [tags.get("addr:housenumber"), tags.get("addr:street")] if x)
    postcode = tags.get("addr:postcode")
    city = tags.get("addr:city") or ("Paris" if dep == "75" else None)
    if postcode and postcode[:2] in DEPARTEMENTS:
        dep = postcode[:2]

    halal_tag = (tags.get("diet:halal") or tags.get("halal") or "").lower()
    cert = first(tags, *CERT_KEYS)
    # Les informations venues d'OpenStreetMap ne sont pas vérifiées par Tayyib ; « limited » = halal partiel
    level = "partiel" if halal_tag == "limited" else "non_verifie"

    wheelchair = (tags.get("wheelchair") or "").lower()
    price, price_est = price_of(tags, amenity) if kind == "restaurant" else (None, False)

    item = {
        "id": el["type"][0] + str(el["id"]),
        "osm": "%s/%s" % (el["type"], el["id"]),
        "name": name,
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "dep": dep,
        "type": amenity,
        "kind": kind if kind != "restaurant" else None,
        "addr": street or None,
        "cp": postcode,
        "city": city,
        "cuisines": cuisines_of(tags, amenity) if kind == "restaurant" else [],
        "cuisineRaw": tags.get("cuisine"),
        "price": price,
        "priceEst": price_est or None,
        "oh": tags.get("opening_hours"),
        "terrace": yes_no(tags.get("outdoor_seating")),
        "takeaway": yes_no(tags.get("takeaway")),
        "delivery": yes_no(tags.get("delivery")),
        "reservation": yes_no(tags.get("reservation")),
        "wheelchair": wheelchair if wheelchair in ("yes", "limited", "no") else None,
        "alcohol": alcohol_of(tags),
        "veg": True if yes_no(tags.get("diet:vegetarian")) or yes_no(tags.get("diet:vegan")) else None,
        "family": family_of(tags),
        "halal": level,
        "halalOnly": True if halal_tag == "only" else None,
        "cert": cert,
        "phone": first(tags, "phone", "contact:phone"),
        "website": first(tags, "website", "contact:website", "url"),
    }
    return {k: v for k, v in item.items() if v is not None}


def overpass(query):
    data = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for attempt in range(2):
        for url in ENDPOINTS:
            try:
                req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=240) as r:
                    return json.load(r)
            except Exception as e:  # noqa: BLE001
                last = e
                print("  échec %s : %s" % (url, e), file=sys.stderr)
                time.sleep(5)
        time.sleep(20)
    raise RuntimeError("Overpass indisponible : %s" % last)


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def recategorize(it):
    """Recalcule les catégories de cuisine d'une entrée conservée (la table de correspondance a pu changer)."""
    it = dict(it)
    if it.get("kind"):
        it["cuisines"] = []
    else:
        it["cuisines"] = cuisines_of({"cuisine": it.get("cuisineRaw") or ""}, it.get("type", "restaurant"))
    if it.get("halal") in ("certifie", "declare"):  # anciens niveaux : informations OSM non vérifiées
        it["halal"] = "non_verifie"
    return it


GEOCODE_URL = "https://data.geopf.fr/geocodage/search"


def geocode_address(query, cache):
    """Coordonnées d'une adresse (Géoplateforme IGN), gardées en cache d'une semaine à l'autre."""
    if query in cache:
        return cache[query]
    try:
        url = GEOCODE_URL + "?" + urllib.parse.urlencode({"q": query, "limit": 1, "index": "address"})
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            feats = json.load(r).get("features") or []
        if feats and (feats[0].get("properties") or {}).get("score", 0) >= 0.5:
            lon, lat = feats[0]["geometry"]["coordinates"]
            p = feats[0]["properties"]
            cache[query] = {"lat": round(lat, 6), "lon": round(lon, 6), "cp": p.get("postcode"), "city": p.get("city")}
            return cache[query]
    except Exception as e:  # noqa: BLE001
        print("::warning::Adresse non trouvée (%s) : %s" % (query, e), file=sys.stderr)
    return None


def apply_overrides(items, overrides, geo_cache=None):
    geo_cache = {} if geo_cache is None else geo_cache
    by_id = {it["id"]: it for it in items}
    for rid in overrides.get("remove", []):
        by_id.pop(rid, None)
    for rid, patch in (overrides.get("edit") or {}).items():
        if rid in by_id:
            for k, v in patch.items():  # family et passport : complétés champ par champ
                if k in ("family", "passport") and isinstance(v, dict) and isinstance(by_id[rid].get(k), dict):
                    by_id[rid][k] = dict(by_id[rid][k], **v)
                else:
                    by_id[rid][k] = v
            by_id[rid] = {k: v for k, v in by_id[rid].items() if v is not None}
    for extra in overrides.get("add", []):
        extra = {k: v for k, v in extra.items() if not k.startswith("_")}
        if extra.get("lat") is None and extra.get("addr"):
            g = geocode_address(" ".join(x for x in [extra.get("addr"), extra.get("cp"), extra.get("city")] if x), geo_cache)
            if g:
                extra["lat"], extra["lon"] = g["lat"], g["lon"]
                extra.setdefault("cp", g.get("cp"))
                extra.setdefault("city", g.get("city"))
        if extra.get("id") and extra.get("name") and extra.get("lat") is not None:
            extra.setdefault("halal", "non_verifie")
            extra.setdefault("cuisines", ["autre"])
            extra.setdefault("dep", str(extra.get("cp") or "75")[:2])
            extra.setdefault("type", "restaurant")
            extra["manual"] = True
            by_id[extra["id"]] = {k: v for k, v in extra.items() if v is not None}
        else:
            print("::warning::Ajout ignoré (position inconnue) : %s" % extra.get("name"), file=sys.stderr)
    return list(by_id.values())


def prune_offers(it, today=None):
    """Les offres arrivées à échéance disparaissent d'elles-mêmes."""
    if not it.get("offers"):
        return it
    today = (today or dt.date.today()).isoformat()
    offers = [o for o in it["offers"] if str(o.get("to") or "9999-12-31") >= today]
    it = dict(it, offers=offers)
    if not offers:
        del it["offers"]
    return it


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--overrides", default="data/overrides.json")
    ap.add_argument("--fixture", help="Fichier JSON local {dep: réponse Overpass} pour les tests")
    ap.add_argument("--min-per-dep", type=int, default=5)
    args = ap.parse_args()

    previous = load_json(args.out, {"items": []})
    prev_items = [i for i in previous.get("items", []) if not i.get("manual")]
    fixture = load_json(args.fixture, None) if args.fixture else None

    items, seen = [], set()
    for i, dep in enumerate(DEPARTEMENTS):
        try:
            if fixture is not None:
                resp = fixture.get(dep, {"elements": []})
            else:
                if i:
                    time.sleep(10)  # politesse envers le serveur Overpass
                print("Département %s…" % dep)
                q = QUERY.replace("{dep}", dep).replace("{extra}", EXTRA_AREA.get(dep, ""))
                resp = overpass(q)
            got = []
            for el in resp.get("elements", []):
                it = convert(el, dep)
                if it and it["id"] not in seen:
                    seen.add(it["id"])
                    got.append(it)
            if len(got) < args.min_per_dep:
                raise RuntimeError("seulement %d résultats" % len(got))
            print("  %d restaurants" % len(got))
            items.extend(got)
        except Exception as e:  # noqa: BLE001
            kept = [recategorize(it) for it in prev_items if it.get("dep") == dep and it["id"] not in seen]
            print("::warning::Département %s non mis à jour (%s). %d entrées précédentes conservées."
                  % (dep, e, len(kept)), file=sys.stderr)
            for it in kept:
                seen.add(it["id"])
            items.extend(kept)

    geo_path = os.path.join(os.path.dirname(os.path.abspath(args.overrides)), "geo_add_cache.json")
    geo_cache = load_json(geo_path, {})
    items = apply_overrides(items, load_json(args.overrides, {}), geo_cache)
    items = [prune_offers(effective_level(it)) for it in items]
    if fixture is None:
        with open(geo_path, "w", encoding="utf-8") as f:
            json.dump(geo_cache, f, ensure_ascii=False, indent=1, sort_keys=True)
    items.sort(key=lambda it: (it["name"].lower(), it["id"]))

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    unchanged = previous.get("items") == items
    out = {
        "updated": previous.get("updated") if unchanged and previous.get("updated") else now,
        "checked": now,
        "count": len(items),
        "source": "OpenStreetMap",
        "license": "ODbL 1.0 — © les contributeurs OpenStreetMap",
        "items": items,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("%d restaurants écrits dans %s" % (len(items), args.out))


if __name__ == "__main__":
    main()
