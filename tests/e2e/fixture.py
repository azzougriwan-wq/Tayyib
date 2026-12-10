"""Jeu de données de recette (jamais publié) : ajoute à dist/data/restaurants.json des fiches piégées
pour les tests de bout en bout. Toutes les fiches ajoutées ont un identifiant « e2e-… » et un nom « Recette … ».

    python3 tests/e2e/fixture.py <dist>

Cas couverts : injection HTML/JS dans les textes, lien javascript:, prix moyen sans source, certification échue,
échéance passée après la génération (rétrogradation à l'affichage), horaires qui passent minuit, commerces."""
import copy
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import fetch_osm  # noqa: E402

XSS = '<img src=x onerror="window.__xss=1">'


def main(dist):
    p = os.path.join(dist, "data", "restaurants.json")
    d = json.load(open(p, encoding="utf-8"))
    base = next(it for it in d["items"] if it.get("dep") == "75" and it.get("addr") and it.get("type") == "restaurant")
    today = dt.date.today()

    def mk(i, **kw):
        it = copy.deepcopy(base)
        for k in ("halalDeclared", "halalExpires", "halalExpired", "halalMissing", "passport", "prixMoyen", "offers", "dishes", "src", "srcName", "verifie", "certBody", "recensementDate", "recensementNote", "menuDate", "menuSrc", "menuBy", "menuScope"):
            it.pop(k, None)
        it.update({"id": "e2e-%s" % i, "osm": None, "lat": base["lat"] + 0.0001 * len(i), "lon": base["lon"]})
        it.update(kw)
        return {k: v for k, v in it.items() if v is not None}

    extra = [
        mk("xss", name="Recette XSS " + XSS, addr="1 rue " + XSS, website="javascript:window.__xss=2", menu="data:text/html,<b>x</b>",
           src="javascript:window.__xss=3", note=XSS, halal="declare", cuisines=["marocaine"], oh="Mo-Su 00:00-24:00"),
        mk("prix", name="Recette Prix sans source", prixMoyen=12, halal="declare", cuisines=["marocaine"]),
        mk("prixok", name="Recette Prix sourcé", prixMoyen={"v": 13, "date": "2026-12-01", "by": "tayyib"}, halal="declare", cuisines=["marocaine"]),
        mk("echu", name="Recette Certificat échu", halal="certification", certBody="Organisme test", verifie="2024-01-15", src="certificat de recette",
           passport={"certRef": "TEST-1", "perimetre": "integral", "certUntil": "2025-01-31"}, cuisines=["turque"]),
        mk("nuit", name="Recette Ouvert la nuit", halal="declare", cuisines=["libanaise"], oh="Mo-Su 18:00-02:00",
           recensementDate="2026-12-10", recensementNote="Déclaration de recette, aucun certificat consulté.",
           src="https://example.org/recette", srcName="Source de recette"),
        mk("boucherie", name="Recette Boucherie", kind="boucherie", type="boucherie", cuisines=[], halal="declare"),
    ]
    items = [fetch_osm.effective_level(it) for it in extra]
    # Vérification encore valide à la génération mais échue à la date d'affichage : simule un site généré hier
    ok = mk("bientot", name="Recette Vérification échue hier", halal="fournisseurs", verifie=(today - dt.timedelta(days=366)).isoformat(),
            src="factures de recette", passport={"docs": ["factures"]}, cuisines=["turque"])
    ok = fetch_osm.effective_level(ok, today - dt.timedelta(days=2))
    assert ok["halal"] == "fournisseurs" and ok.get("halalExpires"), ok
    items.append(ok)
    d["items"] = [it for it in d["items"] if not str(it["id"]).startswith("e2e-")] + items
    d["count"] = len(d["items"])
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    print("Recette : %d fiches de test ajoutées" % len(items))


if __name__ == "__main__":
    main(sys.argv[1])
