#!/usr/bin/env python3
"""Garde-fou V2.5 : aucun service facultatif sans décision propriétaire et nouvelle intégration.
Le build web, le contrôle du site et la publication APK partagent ces règles.
Le prototype de consentement reste testable dans une page de recette isolée.
"""
from pathlib import Path
import re
import sys

DISABLED = ("paypalDonateUrl", "goatcounterCode", "googlePlacesKey", "adsenseClient", "listSlot", "suggestFormUrl")


def service_errors(cfg):
    errors = []
    for field in DISABLED:
        occurrences = list(re.finditer(r"\b" + field + r"\s*:", cfg))
        # Configuration littérale attendue : une seule définition, chaîne vide.
        if len(occurrences) != 1 or not re.match(r"\s*(?:''|\"\")\s*(?=[,}])", cfg[occurrences[0].end():]):
            errors.append(field + " : configuration absente, ambiguë ou non vide ; service verrouillé en V2.5")
    return errors


def legal_errors(root):
    root = Path(root)
    errors = []
    for name in ("mentions-legales.html", "confidentialite.html"):
        p = root / name
        if not p.is_file():
            errors.append(name + " : document absent")
        elif re.search(r'class\s*=\s*["\'][^"\']*\btodo\b|>\s*\[', p.read_text(encoding="utf-8")):
            errors.append(name + " : décisions propriétaire à compléter")
    cfg = (root / "config.js").read_text(encoding="utf-8") if (root / "config.js").is_file() else ""
    if not re.search(r"\bcontactEmail\s*:\s*['\"][^'\"\s@]+@[^'\"\s@]+\.[^'\"\s@]+['\"]", cfg):
        errors.append("config.js : adresse de contact à renseigner")
    return errors


def main():
    root = Path(sys.argv[1])
    cfg = (root / "config.js").read_text(encoding="utf-8")
    errors = service_errors(cfg)
    if "--legal" in sys.argv[2:]:
        errors += legal_errors(root)
    for error in errors:
        print("ERREUR : " + error)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
