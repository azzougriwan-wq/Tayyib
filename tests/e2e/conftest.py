"""Tests de bout en bout (Playwright, Python).

    bash tests/e2e/build.sh /tmp/tayyib-e2e
    E2E_DIST=/tmp/tayyib-e2e python3 -m pytest tests/e2e -q

Variables :
  E2E_DIST      site de recette construit par build.sh (obligatoire)
  E2E_BROWSERS  navigateurs, séparés par des virgules (défaut : chromium). firefox et webkit en CI.
  CHROME_PATH   exécutable Chrome à utiliser pour « chromium » si Playwright n'a pas téléchargé le sien.
"""
import functools
import http.server
import json
import os
import socketserver
import struct
import zlib
import tempfile
import threading

import pytest
from playwright.sync_api import sync_playwright

PORT = 8799
BASE = "http://127.0.0.1:%d/Tayyib/" % PORT
DIST = os.environ.get("E2E_DIST", "")
BROWSERS = [b.strip() for b in os.environ.get("E2E_BROWSERS", "chromium").split(",") if b.strip()]
# Tuile opaque synthétique de 256 px, PNG valide avec longueurs et CRC calculés.
# L'ancienne chaîne hexadécimale avait un bloc IDAT tronqué et un CRC invalide.
def fixture_tile():
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    rows = []
    for y in range(256):
        row = bytearray([0])
        for x in range(256):
            row.extend((247, 247, 240) if x % 32 < 2 or y % 32 < 2 else (219, 228, 213))
        rows.append(row)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 256, 256, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))

PNG = fixture_tile()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@pytest.fixture(scope="session")
def server():
    if not DIST or not os.path.isdir(DIST):
        pytest.exit("E2E_DIST manquant : construisez d'abord le site de recette (tests/e2e/build.sh)", 2)
    root = tempfile.mkdtemp()
    os.symlink(os.path.abspath(DIST), os.path.join(root, "Tayyib"))
    handler = functools.partial(Quiet, directory=root)
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    except OSError:
        # Port déjà servi (aperçu local lancé à la main) : on l'utilise s'il sert bien le même site de recette
        import urllib.request
        with urllib.request.urlopen(BASE + "data/restaurants.json", timeout=5) as r:
            if json.load(r).get("count") != json.load(open(os.path.join(DIST, "data", "restaurants.json"), encoding="utf-8")).get("count"):
                pytest.exit("le port %d sert un autre site" % PORT, 2)
        yield BASE
        return
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield BASE
    httpd.shutdown()


@pytest.fixture(scope="session")
def data():
    return json.load(open(os.path.join(DIST, "data", "restaurants.json"), encoding="utf-8"))


@pytest.fixture(scope="session")
def pages(data):
    """Adresses des fiches de recette, par identifiant."""
    return {it["id"]: it.get("page") for it in data["items"] if str(it["id"]).startswith("e2e-")}


@pytest.fixture(scope="session")
def pw():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session", params=BROWSERS)
def browser(request, pw):
    name = request.param
    kw = {}
    if name == "chromium" and os.environ.get("CHROME_PATH"):
        kw["executable_path"] = os.environ["CHROME_PATH"]
        kw["args"] = ["--no-sandbox"]
    b = getattr(pw, name).launch(**kw)
    b._tayyib_name = name
    yield b
    b.close()


def block_external(context):
    """Aucune requête ne sort : tuiles de carte remplacées par une image locale, le reste refusé et noté."""
    context._external = []

    def route(r):
        url = r.request.url
        if url.startswith("http://127.0.0.1:%d/" % PORT):
            return r.continue_()
        context._external.append(url)
        if "tile.openstreetmap.org" in url:
            return r.fulfill(status=200, content_type="image/png", body=PNG)
        return r.abort()
    context.route("**/*", route)


@pytest.fixture
def ctx(browser, server):
    """Contexte neuf (stockage vide), sans accès extérieur. Erreurs JavaScript collectées."""
    c = browser.new_context(locale="fr-FR", timezone_id="Europe/Paris", viewport={"width": 390, "height": 844})
    block_external(c)
    c._errors = []
    c.on("page", lambda p: p.on("pageerror", lambda e: c._errors.append(str(e))))
    yield c
    c.close()
