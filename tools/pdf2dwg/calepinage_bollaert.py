#!/usr/bin/env python3
"""
Calepinage des brasseurs d'air – École polyvalente 53 rue Bollaert (R+2) -> DXF 1:1 en mètres.

Le PDF (A3, 1/50) superpose des vecteurs exacts (brasseurs, cotes, luminaires,
trame du faux plafond) à un fond de plan scanné. On produit, par page :
  - FOND_PLAN : le scan vectorisé (squelette des traits), hors éléments vectoriels ;
  - PIECE : contour intérieur de la salle (cotes de la chaîne de cotation) ;
  - BRASSEURS : cercles Ø 1,32 m + repère de centre + numéro ;
  - LUMINAIRES, LUMINAIRES_A_DEPLACER, LUMINAIRES_NOUVELLE_POSITION ;
  - TRAME_FAUX_PLAFOND ;
  - COTES : vraies cotes AutoCAD (chaînes murs / brasseurs, hors-tout, diamètre) ;
  - TEXTES / NOTES : nom de salle, hauteurs et règles d'implantation du PDF.

Usage : python calepinage_bollaert.py plan.pdf dossier_sortie
"""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import ezdxf
import numpy as np
import pymupdf
from skimage.morphology import skeletonize

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plans_amiante import text  # noqa: E402  (texte positionné explicitement)
from raster2dxf import simplify, snap_axes, trace_skeleton  # noqa: E402

PT_PER_M = 72 / 25.4 * 1000 / 50      # 1/50 : 1 m = 20 mm = 56,69 pt
DPI = 300
BLUE, BLACK, GREY = (0.0, 0.0, 1.0), (0.0, 0.0, 0.0), (0.73, 0.73, 0.73)

# Par page : zone du plan (pt, page affichée), nom, coin intérieur bas-gauche de la
# salle et dimensions (chaînes de cotes du PDF), notes du PDF.
PAGES = {
    0: dict(nom="CLASSE R+2 (CLE3)", fichier="Bollaert_R2_Classe_brasseurs",
            zone=(25, 140, 595, 670), origine=(74.5, 611.1), W=7.88, H=7.08,
            notes=["Distance entre brasseurs et murs > diamètre = > 1,32 m",
                   "Distance entre brasseurs = 2,5 x diamètre = 3,3 m (dans l'idéal)",
                   "Distance brasseur et FP = 0,35 à 0,25 x diamètre = 0,46 à 0,33 m minimum",
                   "",
                   "Zone sans faux plafond : hauteur brasseur / sol ~2,60 m,",
                   "  distance brasseur / plafond ~35 cm",
                   "Zone avec faux plafond : hauteur brasseur / sol ~2,42 m,",
                   "  distance brasseur / FP ~35 cm, plénum ~18 cm (tige télescopique de 20 cm)",
                   "",
                   "2 luminaires à déplacer (pointillés -> position en bleu)"]),
    1: dict(nom="BIBLIOTHÈQUE R+2", fichier="Bollaert_R2_Bibliotheque_brasseurs",
            zone=(205, 140, 852, 760), origine=(355.1, 591.0), W=8.49, H=5.79,
            notes=["Hauteur brasseur / sol ~2,30 m",
                   "Distance brasseur / FP ~25 cm",
                   "Plénum ~40 cm (tige télescopique de 40 cm)",
                   "",
                   "Calepinage des luminaires à réaliser par SATELEC"]),
}


def rgb(c):
    return tuple(round(v, 2) for v in (c or ()))


def new_doc():
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.M
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LUNITS"] = 2
    doc.header["$DIMDSEP"] = ord(",")
    doc.styles.new("ARIAL", dxfattribs={"font": "arial.ttf"})
    for name, color, lw in [("FOND_PLAN", 8, 13), ("PIECE", 5, 35), ("BRASSEURS", 5, 35),
                            ("LUMINAIRES", 7, 35), ("LUMINAIRES_A_DEPLACER", 7, 18),
                            ("LUMINAIRES_NOUVELLE_POSITION", 5, 35),
                            ("TRAME_FAUX_PLAFOND", 9, 9), ("COTES", 1, 13),
                            ("TEXTES", 2, 18), ("NOTES", 7, 13)]:
        doc.layers.add(name, color=color, lineweight=lw)
    doc.linetypes.add("DASHED", pattern=[0.1, 0.06, -0.04], description="Tirets __ __ __")
    doc.layers.get("LUMINAIRES_A_DEPLACER").dxf.linetype = "DASHED"
    ds = doc.dimstyles.new("COTES_M")
    for k, v in dict(dimtxsty="ARIAL", dimtxt=0.12, dimasz=0.09, dimexe=0.05, dimexo=0.04,
                     dimgap=0.03, dimdec=2, dimdsep=ord(","), dimlunit=2, dimzin=0, dimtad=1,
                     dimtih=0, dimtoh=0, dimclrd=1, dimclre=1, dimclrt=1).items():
        ds.dxf.set(k, v)
    doc.header["$DIMSTYLE"] = "COTES_M"
    doc.header["$TEXTSTYLE"] = "ARIAL"
    return doc


def dim(msp, p1, p2, base, angle=0):
    d = msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, dimstyle="COTES_M",
                           dxfattribs={"layer": "COTES"})
    d.render()


# ------------------------------------------------------------------ fond scanné

def scan_sans_vecteurs(page, zone):
    """Rendu du scan seul : on efface tout ce que dessinent les vecteurs et le texte du PDF."""
    clip = pymupdf.Rect(zone)
    full = page.get_pixmap(dpi=DPI, clip=clip, colorspace=pymupdf.csGRAY)
    img = np.frombuffer(full.samples, np.uint8).reshape(full.height, full.width).copy()

    M = page.rotation_matrix
    tmp = pymupdf.open()
    q = tmp.new_page(width=page.rect.width, height=page.rect.height)
    sh = q.new_shape()
    for dr in page.get_drawings():
        if rgb(dr.get("color")) == (1.0, 1.0, 1.0) and not dr.get("fill"):
            continue                      # cadres blancs : ne masquent rien
        for it in dr["items"]:
            if it[0] == "l":
                sh.draw_line(it[1] * M, it[2] * M)
            elif it[0] == "c":
                sh.draw_bezier(*(v * M for v in it[1:5]))
            elif it[0] == "re":
                sh.draw_rect(it[1] * M)
            elif it[0] == "qu":
                sh.draw_quad(it[1] * M)
        sh.finish(color=(0, 0, 0), fill=(0, 0, 0) if dr.get("fill") else None,
                  width=(dr.get("width") or 0.5) + 1.5)
    for w in page.get_text("words"):
        sh.draw_rect(pymupdf.Rect(w[:4]) * M + (-1, -1, 1, 1))
        sh.finish(color=(0, 0, 0), fill=(0, 0, 0))
    sh.commit()
    mk = q.get_pixmap(dpi=DPI, clip=clip, colorspace=pymupdf.csGRAY)
    mask = np.frombuffer(mk.samples, np.uint8).reshape(mk.height, mk.width) < 200
    mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    img[mask] = 255
    return img


def tracer_fond(msp, page, zone, P):
    img = scan_sans_vecteurs(page, zone)
    ink = (img < 150).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink, 8)
    keep = np.zeros_like(ink)
    for i in range(1, n):                 # écarte lettres du scan et poussières
        if max(st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]) >= 45:
            keep[lab == i] = 1
    s = DPI / 72
    count = 0
    for path in trace_skeleton(skeletonize(keep.astype(bool))):
        if len(path) < 10:
            continue
        sp = snap_axes(simplify(path, 1.5))
        if len(sp) < 2:
            continue
        pts = [P(zone[0] + x / s, zone[1] + y / s) for x, y in sp]
        msp.add_lwpolyline(pts, dxfattribs={"layer": "FOND_PLAN"})
        count += 1
    return count


# ------------------------------------------------------------------ éléments exacts

def rect_m(msp, P, r, layer):
    pts = [P(r.x0, r.y0), P(r.x1, r.y0), P(r.x1, r.y1), P(r.x0, r.y1)]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})


def convert(pdf: Path, out_dir: Path):
    pdoc = pymupdf.open(pdf)
    out = []
    for pno, cfg in PAGES.items():
        page = pdoc[pno]
        M = page.rotation_matrix
        ox, oy = cfg["origine"]
        W, H = cfg["W"], cfg["H"]

        def P(x, y):
            return (round((x - ox) / PT_PER_M, 4), round((oy - y) / PT_PER_M, 4))

        doc = new_doc()
        msp = doc.modelspace()
        nb_fond = tracer_fond(msp, page, cfg["zone"], P)

        # salle
        msp.add_lwpolyline([(0, 0), (W, 0), (W, H), (0, H)], close=True, dxfattribs={"layer": "PIECE"})

        fans, blue_sq, lum, petits = [], [], [], []
        for dr in page.get_drawings():
            r = dr["rect"] * M
            col, fill = rgb(dr.get("color")), rgb(dr.get("fill"))
            kinds = {i[0] for i in dr["items"]}
            if col == BLUE and "c" in kinds and r.width > 60:
                fans.append(r)
            elif fill == BLUE and 30 < r.width < 40 and 30 < r.height < 40:
                blue_sq.append(r)
            elif fill == BLACK and 30 < r.width < 40 and 30 < r.height < 40:
                lum.append(r)
            elif fill == BLACK and r.width < 3 and r.height < 3:
                petits.append(r)
            elif col == GREY or fill == GREY:
                if r.width < 2.5:
                    msp.add_line(P((r.x0 + r.x1) / 2, r.y0), P((r.x0 + r.x1) / 2, r.y1),
                                 dxfattribs={"layer": "TRAME_FAUX_PLAFOND"})
                elif r.height < 2.5:
                    msp.add_line(P(r.x0, (r.y0 + r.y1) / 2), P(r.x1, (r.y0 + r.y1) / 2),
                                 dxfattribs={"layer": "TRAME_FAUX_PLAFOND"})

        # brasseurs, numérotés de gauche à droite puis de haut en bas
        centres = sorted(((round(P(*(r.tl + r.br) / 2)[1], 2), P(*(r.tl + r.br) / 2), r.width / 2 / PT_PER_M)
                          for r in fans), key=lambda t: (-t[0], t[1][0]))
        for i, (_, (cx, cy), rad) in enumerate(centres, 1):
            msp.add_circle((cx, cy), rad, dxfattribs={"layer": "BRASSEURS"})
            for dx, dy in ((0.1, 0), (0, 0.1)):
                msp.add_line((cx - dx, cy - dy), (cx + dx, cy + dy), dxfattribs={"layer": "BRASSEURS"})
            text(msp, f"B{i}", cx + rad * 0.72 + 0.12, cy + rad * 0.72 + 0.1, 0.16, "BRASSEURS")

        # luminaires
        for r in lum:
            rect_m(msp, P, r, "LUMINAIRES")
        for r in blue_sq:
            rect_m(msp, P, r, "LUMINAIRES_NOUVELLE_POSITION")
            # ancienne position : carré en pointillés formé de petits tirets, juste à gauche
            tir = [t for t in petits if r.y0 - 2 < t.y0 < r.y1 + 2 and r.x0 - 40 < t.x0 < r.x0 + 3]
            if tir:
                u = tir[0]
                for t in tir[1:]:
                    u |= t
                rect_m(msp, P, u, "LUMINAIRES_A_DEPLACER")

        # cotes AutoCAD : hors-tout, chaînes murs / brasseurs, diamètre
        xs = sorted({round(c[1][0], 3) for c in centres})
        ys = sorted({round(c[1][1], 3) for c in centres})
        rad = centres[0][2]
        dim(msp, (0, H), (W, H), base=(W / 2, H + 0.45))
        dim(msp, (0, 0), (0, H), base=(-0.55, H / 2), angle=90)
        chaine_x = [0.0] + xs + [W]
        for a, b in zip(chaine_x, chaine_x[1:]):
            dim(msp, (a, ys[0]), (b, ys[0]), base=(a, ys[0]))
        chaine_y = [0.0] + ys + [H]
        xv = xs[0] if pno == 1 else xs[-1]
        for a, b in zip(chaine_y, chaine_y[1:]):
            dim(msp, (xv, a), (xv, b), base=(xv, a), angle=90)
        dim(msp, (xs[0] - rad, ys[-1]), (xs[0] + rad, ys[-1]), base=(xs[0], ys[-1]))   # Ø 1,32

        # textes
        lx = (xs[0] + xs[-1]) / 2 - (0.25 if pno == 0 else 0)   # entre les colonnes de brasseurs
        ly = (ys[0] + ys[-1]) / 2
        text(msp, cfg["nom"], lx, ly + 0.15, 0.18)
        text(msp, f"{W:.2f} × {H:.2f} m (intérieur)".replace(".", ","), lx, ly - 0.15, 0.13)
        nx, ny = W + 1.2, H
        text(msp, f"École polyvalente 53 rue Bollaert – calepinage brasseurs d'air – {cfg['nom']}",
             nx, ny, 0.18, "NOTES", align=None)
        text(msp, f"Brasseurs Ø {2 * rad:.2f} m – unités : mètre (échelle 1:1, plan d'origine au 1/50)"
             .replace(".", ","), nx, ny - 0.32, 0.13, "NOTES", align=None)
        for i, ln in enumerate(cfg["notes"]):
            text(msp, ln, nx, ny - 0.75 - i * 0.24, 0.13, "NOTES", align=None)

        f = out_dir / f"{cfg['fichier']}.dxf"
        doc.saveas(f)
        out.append(f)
        print(f, f"fond: {nb_fond} polylignes, brasseurs: {len(centres)}, luminaires: {len(lum)}, "
                 f"à déplacer: {len(blue_sq)}")
    return out


if __name__ == "__main__":
    o = Path(sys.argv[2])
    o.mkdir(parents=True, exist_ok=True)
    convert(Path(sys.argv[1]), o)
