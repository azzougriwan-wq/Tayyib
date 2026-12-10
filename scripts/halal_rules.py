"""Règles halal de Tayyib côté génération : même logique que www/halal.js, mêmes règles (data/halal-rules.json).

    effective(item, "AAAA-MM-JJ") -> {"level", "declared", "expired", "expiresOn", "missing"}
"""
import datetime as dt
import re
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "data", "halal-rules.json"), encoding="utf-8") as _f:
    RULES = json.load(_f)

LEVELS = [lv["key"] for lv in RULES["levels"]]
VERIFIED = tuple(lv["key"] for lv in RULES["levels"] if lv["verified"])
SHORT = {lv["key"]: lv["short"] for lv in RULES["levels"]}
LONG = {lv["key"]: lv["long"] for lv in RULES["levels"]}
HELP = {lv["key"]: lv["help"] for lv in RULES["levels"]}
BY = RULES["by"]
NATURE = RULES["nature"]


def val(x):
    return x.get("v") if isinstance(x, dict) else x


def by_of(x):
    return x.get("by") if isinstance(x, dict) else None


def is_date(s):
    """AAAA-MM-JJ strict, date réelle (même règle que halal.js : pas de « 2026-W49-2 » ni de 30 février)."""
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return False
    try:
        dt.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def field(it, key):
    pp = it.get("passport") or {}
    v = val(pp[key]) if key in pp else val(it.get(key))
    if isinstance(v, list):
        return v or None
    return None if v == "" else v


def effective(it, today=None, rules=RULES):
    today = today or dt.date.today().isoformat()
    src = it.get("halalDeclared") or it.get("halal")  # statut saisi, même s'il a déjà été rétrogradé
    level = src if src in LEVELS else "non_verifie"
    out = {"level": level, "declared": level, "expired": False, "expiresOn": None, "missing": []}
    if level not in VERIFIED:
        return out
    for k in rules["requirements"].get(level, {}):
        v = field(it, k)
        if v is None or (k == "verifie" and not is_date(v)):
            out["missing"].append(k)
    if out["missing"]:
        out["level"] = "non_verifie"
        return out
    exp = (dt.date.fromisoformat(str(field(it, "verifie"))) + dt.timedelta(days=rules["validityDays"])).isoformat()
    until = field(it, "certUntil")
    if level == "certification" and until and is_date(until) and str(until) < exp:
        exp = str(until)
    out["expiresOn"] = exp
    if today > exp:
        out["level"] = "non_verifie"
        out["expired"] = True
    return out


def all_halal(it, today=None):
    per = (it.get("passport") or {}).get("perimetre")
    if val(per) == "integral":
        b = by_of(per) or "restaurateur"
        if b == "tayyib" and effective(it, today)["level"] in VERIFIED:
            return "verifie"
        if b == "restaurateur" and (it.get("src") or (isinstance(per, dict) and per.get("src"))):
            return "declare"
        return "communautaire"
    return "communautaire" if it.get("halalOnly") else None


def alcohol(it):
    pa = (it.get("passport") or {}).get("alcohol")
    if pa is not None and val(pa) is not None:
        b = by_of(pa) or "restaurateur"
        return {"value": val(pa), "nature": "verifie" if b == "tayyib" else ("declare" if b == "restaurateur" else "communautaire")}
    if isinstance(it.get("alcohol"), bool):
        return {"value": it["alcohol"], "nature": "communautaire"}
    return {"value": None, "nature": None}
