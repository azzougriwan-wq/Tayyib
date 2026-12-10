#!/usr/bin/env python3
"""Régénère les assets de marque à partir de resources/brand-shapes.json.
Les PNG et SVG sont versionnés ; aucun outil supplémentaire requis au build.
Pour régénérer : installer Pillow, puis python3 scripts/make_icons.py.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / "www" / "icons"
RES = ROOT / "resources"
data = json.loads((RES / "brand-shapes.json").read_text(encoding="utf-8"))
C, SHAPES = data["color"], data["shapes"]
PIN = [("pin", "green"), ("fork", "white"), ("cloche", "gold"), ("shine", "white")]
WORD = [("T", "green"), ("a", "green"), ("aHole", None), ("y1", "green"),
        ("y2", "green"), ("i", "green"), ("dot", "green"), ("b", "green"), ("bHole", None)]
PIN_BOX, WORD_BOX, FULL_BOX = (108,32,201,262), (40,283,338,114), (39,32,340,366)


def rgba(bg):
    return C[bg] if bg else (0,0,0,0)


def stamp(img, box, layers, xy, wh, bg):
    """Même géométrie que le SVG ; anticrénelage à deux fois la résolution."""
    w, h = wh
    bx, by, bw, bh = box
    s = min(2*w/bw, 2*h/bh)
    dx, dy = (2*w-bw*s)/2-bx*s, (2*h-bh*s)/2-by*s
    tile = Image.new("RGBA", (2*w, 2*h), rgba(bg))
    d = ImageDraw.Draw(tile)
    for name, col in layers:
        d.polygon([(x*s+dx, y*s+dy) for x,y in SHAPES[name]], fill=rgba(col or bg))
    img.paste(tile.resize((w,h), Image.Resampling.LANCZOS), xy)


def icon(n, bg, ratio):
    img = Image.new("RGBA", (n,n), rgba(bg))
    w = round(n*ratio)
    x = (n-w)//2
    stamp(img, PIN_BOX, PIN, (x,x), (w,w), bg)
    return img


def save(img, path):
    img.save(path, optimize=True)


def path(k):
    return "M" + "L".join(f"{x:g},{y:g}" for x,y in SHAPES[k]) + "Z"


def svg(box, title, body):
    view = " ".join(map(str, box))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" width="{box[2]}" height="{box[3]}" role="img" aria-label="{title}"><title>{title}</title>{body}</svg>\n'


def main():
    ICONS.mkdir(exist_ok=True)
    pin = "".join(f'<path fill="{C[col]}" d="{path(k)}"/>' for k,col in PIN)
    word = f'<path fill="{C["green"]}" fill-rule="evenodd" d="' + "".join(path(k) for k,_ in WORD) + '"/>'
    for name,box,title,body in (
        ("brand-pin.svg", PIN_BOX, "Tayyib — pictogramme", pin),
        ("brand-wordmark.svg", WORD_BOX, "Tayyib", word),
        ("brand-logo.svg", FULL_BOX, "Tayyib — logo", pin+word),
    ):
        (ICONS/name).write_text(svg(box,title,body), encoding="utf-8")
    for name,n,bg,ratio in (
        ("favicon.png",64,None,.92), ("apple-touch-icon.png",180,"ivory",.78),
        ("icon-192.png",192,"ivory",.84), ("icon-512.png",512,"ivory",.84),
        ("icon-maskable-512.png",512,"ivory",.74)
    ):
        save(icon(n,bg,ratio),ICONS/name)
    full = Image.new("RGBA",(512,512),(0,0,0,0))
    stamp(full,FULL_BOX,PIN+WORD,(20,20),(472,472),None)
    save(full,ICONS/"brand-logo.png")
    og = Image.new("RGBA",(1200,630),rgba("ivory"))
    stamp(og,PIN_BOX,PIN,(90,120),(350,390),"ivory")
    stamp(og,WORD_BOX,WORD,(475,200),(635,230),"ivory")
    save(og,ICONS/"og.png")
    save(icon(1024,"ivory",.84),RES/"icon-only.png")
    save(icon(1024,None,.60),RES/"icon-foreground.png")
    save(Image.new("RGBA",(1024,1024),rgba("ivory")),RES/"icon-background.png")
    for name,bg in (("splash.png","ivory"),("splash-dark.png","dark")):
        img = Image.new("RGBA",(2732,2732),rgba(bg))
        stamp(img,PIN_BOX,PIN,(1106,1046),(520,640),bg)
        save(img,RES/name)
    print("Assets Tayyib V2.3 générés")


if __name__ == "__main__":
    main()
