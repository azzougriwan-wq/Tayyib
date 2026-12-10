#!/usr/bin/env python3
"""Contrôle structurel des assets de marque, sans dépendance de développement."""
from pathlib import Path
import struct
import zlib
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sizes = {
    "www/icons/favicon.png": (64,64), "www/icons/apple-touch-icon.png": (180,180),
    "www/icons/icon-192.png": (192,192), "www/icons/icon-512.png": (512,512),
    "www/icons/icon-maskable-512.png": (512,512), "www/icons/og.png": (1200,630),
    "www/icons/brand-logo.png": (512,512),
    "resources/icon-only.png": (1024,1024), "resources/icon-foreground.png": (1024,1024),
    "resources/icon-background.png": (1024,1024),
    "resources/splash.png": (2732,2732), "resources/splash-dark.png": (2732,2732),
}

for name, expected in sizes.items():
    p = (ROOT/name).read_bytes()
    assert p[:8] == b"\x89PNG\r\n\x1a\n", name
    pos, idat, chunks = 8, [], {}
    while pos < len(p):
        n = struct.unpack_from(">I",p,pos)[0]
        typ = p[pos+4:pos+8]
        payload = p[pos+8:pos+8+n]
        assert zlib.crc32(typ+payload)&0xffffffff == struct.unpack_from(">I",p,pos+8+n)[0], name
        if typ == b"IDAT":
            idat.append(payload)
        else:
            chunks[typ] = payload
        pos += 12+n
    assert pos == len(p) and b"IEND" in chunks and idat, name
    w,h,depth,kind,compression,filtering,interlace = struct.unpack(">IIBBBBB",chunks[b"IHDR"])
    assert (w,h) == expected and depth == 8 and compression == filtering == interlace == 0, name
    channels = {0:1,2:3,3:1,4:2,6:4}[kind]
    assert len(zlib.decompress(b"".join(idat))) == (w*channels+1)*h, name
    if name.endswith(("brand-logo.png","icon-foreground.png","favicon.png")):
        assert kind in (4,6) or (kind == 3 and b"tRNS" in chunks), name

for name in ("brand-pin.svg","brand-wordmark.svg","brand-logo.svg"):
    r = ET.parse(ROOT/"www"/"icons"/name).getroot()
    assert r.tag == "{http://www.w3.org/2000/svg}svg" and r.get("viewBox"), name
    assert list(r.iter("{http://www.w3.org/2000/svg}path")), name
    assert not list(r.iter("{http://www.w3.org/2000/svg}image")), name
manifest = json.loads((ROOT/"www"/"manifest.webmanifest").read_text())
for icon in manifest["icons"]:
    assert "www/"+icon["src"] in sizes
print("Identité visuelle : 12 PNG, 3 SVG et manifest contrôlés")
