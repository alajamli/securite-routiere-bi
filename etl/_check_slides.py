"""Controle geometrique du support : shapes hors slide, images deformees, debordement texte."""
import math
import sys
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
DEFAUT = ROOT / "docs" / "soutenance_point_avancement.pptx"
cible = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAUT
if not cible.is_absolute():
    cible = ROOT / cible
prs = Presentation(cible)
W, H = prs.slide_width, prs.slide_height
EMU = 914400
PT = 12700


def pouces(v):
    return round(v / EMU, 2)


def estime(sh):
    """Estimation grossiere de la hauteur de texte necessaire (en points)."""
    tf = sh.text_frame
    largeur_pt = sh.width / PT
    total = 0.0
    for p in tf.paragraphs:
        txt = "".join(r.text for r in p.runs)
        if not txt:
            total += 8
            continue
        taille = max((r.font.size.pt for r in p.runs if r.font.size), default=18)
        # largeur moyenne d'un caractere ~0.48 em pour Segoe UI
        larg = len(txt) * taille * 0.48
        lignes = max(1, math.ceil(larg / max(largeur_pt, 1)))
        inter = p.line_spacing or 1.0
        total += lignes * taille * 1.22 * inter
        total += (p.space_after.pt if p.space_after else 0)
    return total


for i, slide in enumerate(prs.slides, 1):
    print(f"\n=== slide {i}  ({len(slide.shapes)} formes)  slide {pouces(W)} x {pouces(H)} in")
    for sh in slide.shapes:
        x, y, w, h = sh.left, sh.top, sh.width, sh.height
        hors = x < 0 or y < 0 or x + w > W + 1000 or y + h > H + 1000
        ligne = f"  {pouces(x):>5} {pouces(y):>5} {pouces(w):>5} {pouces(h):>5}"
        if hors:
            ligne += "  HORS-SLIDE"
        if sh.shape_type == 13:  # PICTURE
            px, py = sh.image.size
            ligne += f"  IMAGE ratio {px / py:.3f} vs cadre {w / h:.3f}"
            if abs((px / py) / (w / h) - 1) > 0.02:
                ligne += "  DEFORME"
        if sh.has_text_frame and sh.text_frame.text.strip():
            besoin = estime(sh) / 72
            t = sh.text_frame.text.replace("\n", " / ")[:44]
            ligne += f"  texte {besoin:4.2f}in / cadre {pouces(h):4.2f}in  | {t}"
            if besoin > pouces(h) * 1.08:
                ligne += "   <-- DEBORDE"
        print(ligne)
