#!/usr/bin/env python3
"""Contrôle des données saisies à la main avant publication (data/overrides.json, guides.json, plats.json).

    python3 scripts/check_data.py

Erreurs (la publication s'arrête) : statut inconnu, statut vérifié sans date de vérification ni justificatif,
date mal écrite, offre sans dates ou sans intitulé, critère famille inconnu, prix non numérique.
Avertissements : information déclarative sans source, certificat bientôt échu.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import halal_rules  # noqa: E402

LEVELS = set(halal_rules.LEVELS)
BY = {"tayyib", "restaurateur", "communaute", "osm"}
FAMILY = {"chaiseHaute", "menuEnfant", "poussette", "tableLanger", "jeux", "grandesTables", "parking", "groupes", "pmr", "calme"}
PASSPORT = {"certBody", "certRef", "certUntil", "supplier", "docs", "perimetre", "nonHalalMeat", "alcohol", "alcoolCuisine", "preparation"}
PERIMETRES = {"integral", "partiel"}
OFFERS = {"iftar", "suhoor", "buffet", "promo", "menu", "evenement"}
PRICES = {"lt15", "15-30", "gt30"}


def safe_url(u):
    """Même règle que build_seo.safe_url : http(s) avec un domaine, sans espace ni guillemet."""
    if not isinstance(u, str) or not re.fullmatch(r"https?://[^\s\"'<>`]+", u.strip(), re.I):
        return None
    p = urllib.parse.urlparse(u.strip())
    return u.strip() if p.netloc and "." in p.netloc else None


def is_date(s):
    """AAAA-MM-JJ strict, date réelle (même règle que halal.js : pas de « 2026-W49-2 » ni de 30 février)."""
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return False
    try:
        dt.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def check_field(where, x, errors):
    if isinstance(x, dict):
        if "v" not in x:
            errors.append("%s : champ détaillé sans valeur « v »" % where)
        if x.get("by") and x["by"] not in BY:
            errors.append("%s : « by » doit être %s" % (where, ", ".join(sorted(BY))))
        if x.get("date") and not is_date(x["date"]):
            errors.append("%s : date « %s » invalide (AAAA-MM-JJ)" % (where, x["date"]))


def check_item(name, it, errors, warnings, today):
    if "recensementDate" in it:
        date = it["recensementDate"]
        if not is_date(date) or date > today.isoformat():
            errors.append("%s : date de recensement invalide ou future" % name)
        if not safe_url(it.get("src")) or not str(it.get("recensementNote") or "").strip():
            errors.append("%s : recensement sans source HTTP(S) ou précision de périmètre" % name)
    lv = it.get("halal")
    if lv is not None and lv not in LEVELS:
        errors.append("%s : statut halal « %s » inconnu (%s)" % (name, lv, ", ".join(sorted(LEVELS))))
    pp = it.get("passport") or {}
    for k, v in pp.items():
        if k not in PASSPORT:
            errors.append("%s : champ de passeport « %s » inconnu" % (name, k))
        check_field("%s / passport.%s" % (name, k), v, errors)
    if lv in halal_rules.VERIFIED:
        need = halal_rules.RULES["requirements"][lv]
        r = halal_rules.effective(it, today.isoformat())
        for k in r["missing"]:
            errors.append("%s : le statut « %s » exige %s (%s) — sans cette pièce, il s'affiche « non vérifié »" % (name, lv, need[k], k))
    per = halal_rules.val(pp.get("perimetre"))
    if per is not None and per not in PERIMETRES:
        errors.append("%s : passport.perimetre doit valoir integral ou partiel" % name)
    until = pp.get("certUntil")
    until = until.get("v") if isinstance(until, dict) else until
    if until:
        if not is_date(until):
            errors.append("%s : certUntil « %s » invalide" % (name, until))
        elif (dt.date.fromisoformat(until) - today).days < 30:
            warnings.append("%s : certificat échu ou valable moins de 30 jours (%s)" % (name, until))
    if lv in ("declare", "partiel") and not it.get("src") and lv is not None:
        warnings.append("%s : statut « %s » sans source (src)" % (name, lv))
    if it.get("verifie") and not is_date(it["verifie"]):
        errors.append("%s : verifie « %s » invalide" % (name, it["verifie"]))
    for k, v in (it.get("family") or {}).items():
        if k not in FAMILY:
            errors.append("%s : critère famille « %s » inconnu (%s)" % (name, k, ", ".join(sorted(FAMILY))))
        check_field("%s / family.%s" % (name, k), v, errors)
    for i, d in enumerate(it.get("dishes") or []):
        if not d.get("name"):
            errors.append("%s : plat n°%d sans nom" % (name, i + 1))
        if "price" in d and not isinstance(d["price"], (int, float)):
            errors.append("%s : prix du plat « %s » non numérique" % (name, d.get("name")))
    if it.get("dishes") and not is_date(it.get("menuDate")):
        errors.append("%s : carte sans date de relevé (menuDate)" % name)
    if it.get("dishes") and not (it.get("menuSrc") or it.get("menuBy") in ("tayyib", "restaurateur")):
        errors.append("%s : carte sans source (menuSrc, ou menuBy « tayyib » / « restaurateur ») — prix non affichés" % name)
    pm = it.get("prixMoyen")
    if pm is not None:
        check_field("%s / prixMoyen" % name, pm, errors)
        v = pm.get("v") if isinstance(pm, dict) else pm
        if not isinstance(v, (int, float)):
            errors.append("%s : prixMoyen doit être un nombre" % name)
        if not (isinstance(pm, dict) and is_date(pm.get("date")) and (pm.get("src") or pm.get("by") in ("tayyib", "restaurateur"))):
            errors.append("%s : prixMoyen sans date ni source ({\"v\": 18, \"date\": \"AAAA-MM-JJ\", \"src\": lien ou document, ou \"by\": \"tayyib\" | \"restaurateur\"}) — il ne serait pas affiché" % name)
    if it.get("price") is not None and it["price"] not in PRICES:
        errors.append("%s : price doit être %s" % (name, ", ".join(sorted(PRICES))))
    for k in ("website", "menu"):
        if it.get(k) is not None and not safe_url(it[k]):
            errors.append("%s : %s « %s » n'est pas une adresse http(s) valide" % (name, k, str(it[k])[:60]))
    srcs = [("src", it.get("src")), ("menuSrc", it.get("menuSrc"))] + [("offers.src", o.get("src")) for o in it.get("offers") or []]
    for k, v in srcs:
        if isinstance(v, str) and re.match(r"\s*[a-z][a-z0-9+.-]*:", v, re.I) and not safe_url(v):
            errors.append("%s : %s « %s » : seules les adresses http(s) sont acceptées comme lien" % (name, k, v[:60]))
    for o in it.get("offers") or []:
        t = o.get("title") or "?"
        if o.get("type") not in OFFERS:
            errors.append("%s : offre « %s » de type inconnu (%s)" % (name, t, ", ".join(sorted(OFFERS))))
        if not o.get("title"):
            errors.append("%s : offre sans intitulé" % name)
        if not (is_date(o.get("from")) and is_date(o.get("to"))):
            errors.append("%s : offre « %s » sans dates valides (from, to)" % (name, t))
        elif o["from"] > o["to"]:
            errors.append("%s : offre « %s » finit avant de commencer" % (name, t))
        if "price" in o and not isinstance(o["price"], (int, float)):
            errors.append("%s : prix de l'offre « %s » non numérique" % (name, t))
        if not o.get("src") and o.get("by") != "tayyib":
            warnings.append("%s : offre « %s » sans source" % (name, t))


def main(root=ROOT, today=None):
    today = today or dt.date.today()
    errors, warnings = [], []
    with open(os.path.join(root, "data", "overrides.json"), encoding="utf-8") as f:
        ov = json.load(f)
    for rid, patch in (ov.get("edit") or {}).items():
        check_item(rid, patch, errors, warnings, today)
    ids = set()
    for it in ov.get("add") or []:
        name = it.get("id") or it.get("name") or "?"
        if not str(it.get("id", "")).startswith("x-"):
            errors.append("%s : l'identifiant d'un ajout commence par « x- »" % name)
        if it.get("id") in ids:
            errors.append("%s : identifiant en double" % name)
        ids.add(it.get("id"))
        if not it.get("name"):
            errors.append("%s : nom manquant" % name)
        if not (it.get("addr") or it.get("lat") is not None):
            errors.append("%s : adresse (addr) ou position (lat, lon) nécessaire" % name)
        check_item(name, it, errors, warnings, today)
    with open(os.path.join(root, "data", "guides.json"), encoding="utf-8") as f:
        g = json.load(f)
    for k, ev in (g.get("events") or {}).items():
        if ev.get("datesStatus") and ev["datesStatus"] not in ("previsionnelles", "officielles"):
            errors.append("événement %s : datesStatus doit valoir previsionnelles ou officielles" % k)
        if ev.get("active", "auto") not in ("auto", "on", "off", True, False):
            errors.append("événement %s : active doit valoir auto, on ou off" % k)
        for d in ("from", "to", "start", "end"):
            if ev.get(d) and not is_date(ev[d]):
                errors.append("événement %s : %s « %s » invalide" % (k, d, ev[d]))
    with open(os.path.join(root, "data", "plats.json"), encoding="utf-8") as f:
        pl = json.load(f)
    for k, d in (pl.get("plats") or {}).items():
        if not d.get("label"):
            errors.append("plat %s : label manquant" % k)
    for w in warnings:
        print("::warning::%s" % w)
    for x in errors:
        print("::error::%s" % x)
    print("Données contrôlées : %d erreur(s), %d avertissement(s)" % (len(errors), len(warnings)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
