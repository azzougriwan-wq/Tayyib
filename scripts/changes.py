#!/usr/bin/env python3
"""Journal des changements (nouveautés, statuts halal, certifications, offres) d'une mise à jour à l'autre.

    python3 scripts/changes.py --old /tmp/avant.json --new www/data/restaurants.json --log www/data/changes.json

Le journal alimente la page « Nouveautés », le flux RSS et les alertes du site. Au premier lancement
(journal absent), il enregistre seulement la date de départ : la liste existante n'est pas « nouvelle ».
"""
import argparse
import datetime as dt
import json
import os

KEEP_DAYS = 120
MAX_ITEMS = 500
INFO_FIELDS = {"addr": "adresse", "oh": "horaires", "phone": "téléphone", "website": "site web"}


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def entry(it, t, day, **extra):
    e = {"d": day, "id": it["id"], "name": it.get("name", ""), "t": t, "lat": it.get("lat"), "lon": it.get("lon"),
         "dep": it.get("dep"), "cuisines": it.get("cuisines") or []}
    if it.get("kind"):
        e["kind"] = it["kind"]
    if it.get("city") or it.get("loc"):
        e["loc"] = it.get("loc") or it.get("city")
    e.update({k: v for k, v in extra.items() if v})
    return e


def offer_key(o):
    return "%s|%s|%s" % (o.get("type"), o.get("title"), o.get("from"))


def diff(old_items, new_items, day):
    old = {it["id"]: it for it in old_items}
    new = {it["id"]: it for it in new_items}
    out = []
    for rid, it in new.items():
        prev = old.get(rid)
        if prev is None:
            out.append(entry(it, "nouveau", day))
            continue
        if prev.get("halal") != it.get("halal"):
            t = "certification" if it.get("halal") in ("certification", "fournisseurs") else "statut"
            out.append(entry(it, t, day, **{"from": prev.get("halal"), "to": it.get("halal")}))
        known = {offer_key(o) for o in prev.get("offers") or []}
        for o in it.get("offers") or []:
            if offer_key(o) not in known:
                out.append(entry(it, "offre", day, offer=o.get("title")))
        if (prev.get("dishes") or []) != (it.get("dishes") or []) and it.get("dishes"):
            out.append(entry(it, "menu", day))
        fields = [label for k, label in INFO_FIELDS.items() if prev.get(k) != it.get(k)]
        if fields:
            out.append(entry(it, "infos", day, fields=fields))
    for rid, it in old.items():
        if rid not in new:
            out.append(entry(it, "ferme", day))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--today")
    a = ap.parse_args()
    day = a.today or dt.date.today().isoformat()
    log = load(a.log, None)
    if log is None:
        log = {"since": day, "items": []}
        print("Journal créé : suivi des changements à partir du %s" % day)
    else:
        old = load(a.old, {}).get("items")
        new = load(a.new, {}).get("items") or []
        if old:
            fresh = diff(old, new, day)
            # Une même mise à jour relancée le même jour ne crée pas de doublons
            seen = {(c["id"], c["t"], c["d"], c.get("offer")) for c in log.get("items", [])}
            fresh = [c for c in fresh if (c["id"], c["t"], c["d"], c.get("offer")) not in seen]
            log["items"] = fresh + log.get("items", [])
            print("%d changement(s) enregistré(s)" % len(fresh))
        limit = (dt.date.fromisoformat(day) - dt.timedelta(days=KEEP_DAYS)).isoformat()
        log["items"] = [c for c in log.get("items", []) if c["d"] >= limit][:MAX_ITEMS]
    os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
    with open(a.log, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
