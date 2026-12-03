"""
Dessine le schema en constellation (facts + dimensions).

Deux sorties :
  docs/img/00_modele.png        format document (4/3, avec titre) -> rapport
  docs/img/00_modele_slide.png  format 2:1, sans titre, polices 1:1 -> soutenance

Usage : python etl/96_schema_image.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "docs" / "img"

NAVY = "#1f3b5c"
BLEU = "#2b6cb0"
CLAIR = "#e9f1fa"
GRIS = "#8a99ab"

CONTENU = {
    "dim_temps": ("dim_temps", ["Jour → Mois → Trimestre → Année"]),
    "dim_conditions": ("dim_conditions  (junk)", ["Lumière · Météo · Agglo · Intersection"]),
    "dim_heure": ("dim_heure", ["Heure → Tranche horaire"]),
    "dim_geo": ("dim_geo  (SCD2)", ["Commune → Département → Région"]),
    "d_uc": ("dim_usager_cat", ["Conducteur · Passager · Piéton"]),
    "d_mo": ("dim_mode", ["catv → mode de déplacement"]),
    "d_gr": ("dim_gravite", ["Indemné · Tué · Blessé grave / léger"]),
    "fa": ("fait_accidents", ["grain : 1 ligne = 1 accident corporel",
                              "nb_tués · nb_blessés_graves · nb_blessés_légers",
                              "nb_indemnes · nb_usagers · nb_vehicules",
                              "mesures additives"]),
    "fu": ("fait_usagers", ["grain : 1 ligne = 1 usager impliqué",
                            "âge (non additif) · sexe · gravité",
                            "619 971 lignes"]),
    "fp": ("fait_population", ["grain : 1 commune × 1 année",
                               "population (semi-additive)"]),
}

FORMATS = {
    "docs": dict(
        fichier="00_modele.png", fig=(12.0, 8.2), ft=10.5, fl=7.6,
        dh=0.44, dl=0.19, titre=True,
        pos={
            "dim_temps": (0.20, 6.05, 2.75, 0.90),
            "dim_conditions": (0.20, 4.95, 2.75, 0.90),
            "dim_heure": (0.20, 3.85, 2.75, 0.90),
            "dim_geo": (0.20, 2.75, 2.75, 0.90),
            "fa": (3.95, 5.55, 4.30, 1.65),
            "fu": (3.95, 3.20, 4.30, 1.60),
            "fp": (3.95, 0.85, 4.30, 1.15),
            "d_uc": (8.75, 5.90, 2.95, 0.90),
            "d_mo": (8.75, 4.70, 2.95, 0.90),
            "d_gr": (8.75, 3.50, 2.95, 0.90),
        },
        legende=(8.75, 0.85, 2.95, 1.65),
        legende_lignes=["3 faits · 7 dimensions", "dimensions conformes :",
                        "temps · heure · geo", "dim_geo : 34 970 versions SCD2",
                        "faits : 273 226 / 619 971 / 174 850"],
        route=dict(points=[(0.20, 3.05), (0.02, 3.05), (0.02, 1.42), (3.88, 1.42)]),
        label_pop=(1.55, 1.20),
        ylim=(0, 8.2),
    ),
    "slide": dict(
        fichier="00_modele_slide.png", fig=(11.6, 5.75), ft=11.0, fl=8.6,
        dh=0.46, dl=0.22, titre=False,
        pos={
            "dim_temps": (0.10, 4.52, 2.85, 0.95),
            "dim_conditions": (0.10, 3.45, 2.85, 0.95),
            "dim_heure": (0.10, 2.38, 2.85, 0.95),
            "dim_geo": (0.10, 1.31, 2.85, 0.95),
            "fa": (3.45, 4.35, 4.55, 1.32),
            "fu": (3.45, 2.62, 4.55, 1.32),
            "fp": (3.45, 1.00, 4.55, 1.15),
            "d_uc": (8.55, 4.50, 2.95, 0.95),
            "d_mo": (8.55, 3.42, 2.95, 0.95),
            "d_gr": (8.55, 2.34, 2.95, 0.95),
        },
        legende=(8.55, 0.95, 2.95, 1.05),
        legende_lignes=["3 faits · 7 dimensions", "conformes : temps · heure · geo",
                        "dim_geo : SCD2 (34 970 versions)"],
        route=dict(points=[(1.52, 1.31), (1.52, 0.72), (3.26, 0.72),
                           (3.26, 1.58), (3.42, 1.58)]),
        label_pop=(2.45, 0.52),
        ylim=(0.30, 5.75),
    ),
}


def dessiner(cfg):
    W, H = cfg["fig"]
    ft, fl = cfg["ft"], cfg["fl"]
    pos = cfg["pos"]

    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(-0.18, W)
    ax.set_ylim(*cfg["ylim"])
    ax.axis("off")

    def boite(cle):
        x, y, w, h = pos[cle]
        titre, lignes = CONTENU[cle]
        fait = cle in ("fa", "fu", "fp")
        face = NAVY if fait else CLAIR
        txt = "white" if fait else NAVY
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                                    boxstyle="round,pad=0.02,rounding_size=0.08",
                                    linewidth=1.6, edgecolor=NAVY if fait else BLEU,
                                    facecolor=face, zorder=3))
        ax.text(x + w / 2, y + h - 0.16, titre, ha="center", va="top",
                fontsize=ft, fontweight="bold", color=txt, zorder=4)
        for i, ln in enumerate(lignes):
            ax.text(x + w / 2, y + h - cfg["dh"] - i * cfg["dl"], ln, ha="center",
                    va="top", fontsize=fl, color=txt, zorder=4)
        return (x, y, w, h)

    def point(b, cote, offset=0.5):
        x, y, w, h = b
        return {
            "right": (x + w, y + h * offset),
            "left": (x, y + h * offset),
            "top": (x + w * offset, y + h),
            "bottom": (x + w * offset, y),
        }[cote]

    def lien(pa, pb, couleur=GRIS, rad=0.0, style="-|>"):
        ax.add_patch(FancyArrowPatch(pa, pb, arrowstyle=style, mutation_scale=11,
                                     linewidth=1.3, color=couleur, zorder=2,
                                     connectionstyle=f"arc3,rad={rad}",
                                     shrinkA=3, shrinkB=3))

    b = {cle: boite(cle) for cle in pos}

    for cle in ("dim_temps", "dim_conditions", "dim_heure", "dim_geo"):
        lien(point(b[cle], "right", 0.55), point(b["fa"], "left",
              {"dim_temps": 0.88, "dim_conditions": 0.66,
               "dim_heure": 0.44, "dim_geo": 0.24}[cle]), rad=0.04)
    for cle in ("d_uc", "d_mo", "d_gr"):
        lien(point(b[cle], "left", 0.45), point(b["fu"], "right",
              {"d_uc": 0.80, "d_mo": 0.50, "d_gr": 0.22}[cle]), rad=0.02)
    lien(point(b["dim_geo"], "right", 0.30), point(b["fu"], "left", 0.55), rad=-0.06)
    lien(point(b["fa"], "bottom", 0.50), point(b["fu"], "top", 0.50), couleur=NAVY)

    fa, fu = pos["fa"], pos["fu"]
    ax.text(fa[0] + fa[2] * 0.53, (fa[1] + fu[1] + fu[3]) / 2, "1 .. N",
            ha="left", va="center", fontsize=fl + 0.6, color=NAVY, fontweight="bold")

    # dim_geo -> fait_population : contournement par la gauche
    pts = cfg["route"]["points"]
    ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]],
            color=GRIS, linewidth=1.3, zorder=2, solid_joinstyle="round")
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>", color=GRIS, linewidth=1.3))
    ax.text(cfg["label_pop"][0], cfg["label_pop"][1], "population (commune × année)",
            fontsize=fl - 0.2, color=GRIS, va="top", ha="center")

    # legende
    lx, ly, lw, lh = cfg["legende"]
    ax.add_patch(FancyBboxPatch((lx, ly), lw, lh,
                                boxstyle="round,pad=0.02,rounding_size=0.08",
                                linewidth=1.2, edgecolor="#cbd5e0", facecolor="white"))
    ax.text(lx + 0.20, ly + lh - 0.22, "Constellation", fontsize=9.5,
            fontweight="bold", color=NAVY)
    for i, ln in enumerate(cfg["legende_lignes"]):
        ax.text(lx + 0.20, ly + lh - 0.50 - i * 0.24, ln,
                fontsize=fl - 0.4 if i else fl, color=NAVY if i < 3 else GRIS)

    if cfg["titre"]:
        ax.text(-0.05, H - 0.28, "Modèle en constellation — entrepôt « Sécurité routière »",
                fontsize=13.5, fontweight="bold", color=NAVY)
        ax.text(-0.05, H - 0.60, "3 tables de faits à grains exacts, 7 dimensions partagées",
                fontsize=9.2, color=GRIS)

    fig.tight_layout()
    fig.savefig(IMG / cfg["fichier"], bbox_inches="tight", facecolor="white", dpi=200)
    plt.close(fig)
    print(f"  docs/img/{cfg['fichier']}")


for cle in ("docs", "slide"):
    dessiner(FORMATS[cle])
