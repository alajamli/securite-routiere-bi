"""
Genere les graphiques de la soutenance a partir de l'entrepot.
Sortie : docs/img/*.png
Usage  : python etl/97_graphiques.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import psycopg

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "docs" / "img"
IMG.mkdir(parents=True, exist_ok=True)

DB = dict(host="127.0.0.1", port=5434, dbname="dw_accidents", user="postgres")

BLEU = "#2b6cb0"
ROUGE = "#c53030"
GRIS = "#4a5568"

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#cbd5e0",
    "axes.labelcolor": GRIS,
    "xtick.color": GRIS,
    "ytick.color": GRIS,
    "figure.dpi": 150,
})


def q(cur, sql):
    cur.execute(sql)
    return cur.fetchall()


def fig_annuel(cur):
    rows = q(cur, "SELECT annee, nb_accidents, nb_tues FROM v_kpi_annee ORDER BY annee")
    ans = [str(r[0]) for r in rows]
    acc = [r[1] for r in rows]
    tues = [r[2] for r in rows]

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.bar(ans, acc, color="#bee3f8", width=0.6)
    ax.set_ylabel("Accidents corporels")
    ax.set_ylim(0, max(acc) * 1.22)
    ax.yaxis.set_major_formatter(lambda v, p: f"{int(v):,}".replace(",", " "))
    for x, v in zip(ans, acc):
        ax.text(x, v + max(acc) * 0.02, f"{v:,}".replace(",", " "),
                ha="center", fontsize=9, color=BLEU)

    ax2 = ax.twinx()
    ax2.plot(ans, tues, color=ROUGE, marker="o", linewidth=2.4)
    ax2.set_ylabel("Personnes tuées", color=ROUGE)
    ax2.set_ylim(0, max(tues) * 1.75)
    ax2.yaxis.set_major_formatter(lambda v, p: f"{int(v):,}".replace(",", " "))
    for x, v in zip(ans, tues):
        ax2.text(x, v - max(tues) * 0.09, f"{v:,}".replace(",", " "),
                 ha="center", va="top", fontsize=9, color=ROUGE, fontweight="bold")

    ax.set_title("Accidents corporels et personnes tuées par an (2019-2023)",
                 loc="left", fontsize=12, color="#1a202c", pad=12)
    fig.tight_layout()
    fig.savefig(IMG / "01_annuel.png", bbox_inches="tight")
    plt.close(fig)


def fig_modes(cur):
    rows = q(cur, """
        SELECT mode, SUM(nb_tues)::int AS tues
        FROM v_usagers_mode GROUP BY mode ORDER BY tues DESC
    """)
    rows = [r for r in rows if r[0] != "Non determine"]
    labels = [r[0] for r in rows][::-1]
    vals = [r[1] for r in rows][::-1]
    colors = [ROUGE if v == max(vals) else BLEU for v in vals]

    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.barh(labels, vals, color=colors, height=0.65)
    ax.set_xlabel("Personnes tuées (2019-2023)")
    ax.set_xlim(0, max(vals) * 1.18)
    for y, v in enumerate(vals):
        ax.text(v + max(vals) * 0.015, y, f"{v:,}".replace(",", " "),
                va="center", fontsize=9, color=GRIS)
    ax.set_title("Personnes tuées par mode de déplacement", loc="left",
                 fontsize=12, color="#1a202c", pad=12)
    fig.tight_layout()
    fig.savefig(IMG / "02_modes.png", bbox_inches="tight")
    plt.close(fig)


def fig_taux(cur):
    rows = q(cur, """
        SELECT nom_departement, taux_tues_100k, nb_tues, population
        FROM v_taux_100k WHERE annee = 2023
        ORDER BY taux_tues_100k DESC LIMIT 10
    """)
    labels = [r[0] for r in rows][::-1]
    vals = [float(r[1]) for r in rows][::-1]
    tues = [r[2] for r in rows][::-1]

    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    ax.barh(labels, vals, color=BLEU, height=0.65)
    ax.set_xlabel("Tués pour 100 000 habitants (2023)")
    ax.set_xlim(0, max(vals) * 1.25)
    for y, (v, t) in enumerate(zip(vals, tues)):
        ax.text(v + max(vals) * 0.02, y, f"{v:.1f}  ({t} tués)",
                va="center", fontsize=9, color=GRIS)
    ax.set_title("Départements les plus dangereux rapportés à leur population",
                 loc="left", fontsize=12, color="#1a202c", pad=12)
    fig.tight_layout()
    fig.savefig(IMG / "03_taux_2023.png", bbox_inches="tight")
    plt.close(fig)


def main():
    conn = psycopg.connect(**DB)
    cur = conn.cursor()
    fig_annuel(cur)
    fig_modes(cur)
    fig_taux(cur)
    conn.close()
    for p in sorted(IMG.glob("*.png")):
        print(f"  {p.name:<22} {p.stat().st_size/1024:6.1f} Ko")


if __name__ == "__main__":
    main()
