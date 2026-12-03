"""
Genere le support de soutenance (point d'avancement, 5 slides).
Sortie : docs/soutenance_point_avancement.pptx

Usage : python etl/95_slides.py
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "docs" / "img"
OUT = ROOT / "docs" / "soutenance_point_avancement.pptx"

NAVY = RGBColor(0x1F, 0x3B, 0x5C)
BLEU = RGBColor(0x2B, 0x6C, 0xB0)
ROUGE = RGBColor(0xC5, 0x30, 0x30)
GRIS = RGBColor(0x4A, 0x55, 0x68)
CLAIR = RGBColor(0xE9, 0xF1, 0xFA)
BLANC = RGBColor(0xFF, 0xFF, 0xFF)
FOND = RGBColor(0xF7, 0xFA, 0xFC)

W, H = 13.333, 7.5
POLICE = "Segoe UI"

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
VIDE = prs.slide_layouts[6]


def zone(slide, x, y, w, h, fond=None, bord=None, forme=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(forme, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if fond is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fond
    if bord is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = bord
        s.line.width = Pt(1)
    if s.has_text_frame:
        s.text_frame.text = ""
    return s


def texte(slide, x, y, w, h, contenu, taille=14, gras=False, couleur=GRIS,
          align=PP_ALIGN.LEFT, ancre=MSO_ANCHOR.TOP, interligne=1.0):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancre
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    lignes = contenu if isinstance(contenu, list) else [contenu]
    for i, ligne in enumerate(lignes):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = interligne
        if isinstance(ligne, tuple):
            txt, gras_l, coul_l, taille_l = ligne
        else:
            txt, gras_l, coul_l, taille_l = ligne, gras, couleur, taille
        r = p.add_run()
        r.text = txt
        r.font.size = Pt(taille_l)
        r.font.bold = gras_l
        r.font.color.rgb = coul_l
        r.font.name = POLICE
    return tb


def puces(slide, x, y, w, h, items, taille=13.5, couleur=GRIS, interligne=1.05):
    """items : liste de (texte, niveau) ; niveau 0 = pastille, 1 = tiret."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, (txt, niveau) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = interligne
        p.space_after = Pt(7 if niveau == 0 else 3)
        avant = "▪  " if niveau == 0 else "      –  "
        r = p.add_run()
        r.text = avant + txt
        r.font.size = Pt(taille if niveau == 0 else taille - 1.5)
        r.font.name = POLICE
        r.font.bold = niveau == 0 and txt.endswith(":")
        r.font.color.rgb = couleur if niveau else NAVY
    return tb


def entete(slide, titre, surtitre=None, numero=None):
    zone(slide, 0, 0, W, H, fond=BLANC)
    zone(slide, 0, 0, W, 1.02, fond=NAVY)
    zone(slide, 0, 1.02, W, 0.055, fond=ROUGE)
    texte(slide, 0.6, 0.20, 9.8, 0.62, titre, taille=25, gras=True, couleur=BLANC,
          ancre=MSO_ANCHOR.MIDDLE)
    if surtitre:
        texte(slide, 0.62, 0.66, 9.8, 0.3, surtitre, taille=11.5, couleur=RGBColor(0xB9, 0xCC, 0xE0))
    if numero:
        texte(slide, W - 1.25, 0.30, 0.65, 0.4, numero, taille=13, gras=True,
              couleur=RGBColor(0xB9, 0xCC, 0xE0), align=PP_ALIGN.RIGHT)


def pied(slide, txt="Projet BI — IITWM 2026-2027 — Thème P2 : sécurité routière"):
    zone(slide, 0.6, 7.02, W - 1.2, 0.012, fond=RGBColor(0xD5, 0xDF, 0xE8))
    texte(slide, 0.6, 7.10, 9.5, 0.3, txt, taille=9, couleur=RGBColor(0x8A, 0x99, 0xAB))


def kpi(slide, x, y, w, valeur, libelle, couleur=NAVY, h=1.12):
    zone(slide, x, y, w, h, fond=CLAIR)
    zone(slide, x, y, 0.055, h, fond=couleur)
    texte(slide, x + 0.16, y + 0.11, w - 0.24, 0.52, valeur, taille=24, gras=True, couleur=couleur)
    texte(slide, x + 0.16, y + 0.68, w - 0.24, 0.38, libelle, taille=9.5, couleur=GRIS)


# =====================================================================
# 1. TITRE
# =====================================================================
s = prs.slides.add_slide(VIDE)
zone(s, 0, 0, W, H, fond=NAVY)
zone(s, 0, 0, 0.24, H, fond=ROUGE)
zone(s, 7.9, 1.05, 0.02, 5.2, fond=RGBColor(0x3C, 0x5A, 0x7C))

texte(s, 0.95, 1.05, 6.6, 0.4, "PROJET DÉCISIONNEL  ·  POINT D'AVANCEMENT",
      taille=12, gras=True, couleur=RGBColor(0xB9, 0xCC, 0xE0))
texte(s, 0.95, 1.55, 6.9, 2.3,
      ["Sécurité routière", "en France"], taille=46, gras=True, couleur=BLANC, interligne=0.95)
zone(s, 0.98, 3.32, 1.6, 0.05, fond=ROUGE)
texte(s, 0.95, 3.60, 6.6, 0.85,
      "De la donnée ouverte au tableau de bord décisionnel",
      taille=17, couleur=RGBColor(0xD6, 0xE3, 0xEF))
texte(s, 0.95, 4.32, 6.7, 1.4,
      ["Accidents corporels BAAC 2019-2023  +  référentiel géographique et population",
       "PostgreSQL  ·  Python  ·  Grafana"],
      taille=12.5, couleur=RGBColor(0xB9, 0xCC, 0xE0), interligne=1.5)

texte(s, 0.95, 6.30, 6.6, 0.7,
      ["Équipe de 3  ·  IITWM 2026-2027", "25 novembre 2026"],
      taille=11, couleur=RGBColor(0x93, 0xAA, 0xC4), interligne=1.4)

# encart problématique
zone(s, 8.35, 1.35, 4.1, 3.95, fond=RGBColor(0x27, 0x47, 0x6D))
texte(s, 8.68, 1.60, 3.5, 0.35, "LA PROBLÉMATIQUE", taille=10.5, gras=True,
      couleur=RGBColor(0xFC, 0x81, 0x81))
texte(s, 8.68, 2.00, 3.45, 2.3,
      ["Les fichiers BAAC sont annuels, hétérogènes et sans lien avec la démographie.",
       "Aucun ne répond directement à :",
       "« Où et sur quels modes le risque est-il le plus élevé, rapporté à la population ? »"],
      taille=12.5, couleur=BLANC, interligne=1.35)
zone(s, 8.68, 4.55, 3.45, 0.012, fond=RGBColor(0x44, 0x63, 0x86))
texte(s, 8.68, 4.70, 3.45, 0.4, "→ 5 indicateurs · 4 axes d'analyse",
      taille=12, gras=True, couleur=RGBColor(0xFC, 0x81, 0x81))
texte(s, 8.68, 5.02, 3.45, 0.32, "temps · géographie · mode · conditions",
      taille=9.5, couleur=RGBColor(0x93, 0xAA, 0xC4))


# =====================================================================
# 2. SOURCES ET QUALITE
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Des sources ouvertes, mais pas propres", "1. Sources et qualité des données", "2/5")
pied(s)

cartes = [
    ("BAAC — accidents corporels", "ONISR / data.gouv.fr", "Licence Ouverte 2.0",
     ["2019 → 2023", "18 CSV  ·  195 Mo", "273 226 accidents"]),
    ("Référentiel géographique", "geo.api.gouv.fr (INSEE)", "Licence Ouverte 2.0",
     ["snapshot courant", "communes / dép. / régions", "34 969 communes"]),
    ("Population communale", "INSEE (via geo.api)", "Licence Ouverte 2.0",
     ["millésime courant", "attribut du référentiel", "174 850 lignes chargées"]),
]
for i, (titre, prod, lic, infos) in enumerate(cartes):
    x = 0.6 + i * 4.12
    zone(s, x, 1.42, 3.86, 2.28, fond=CLAIR)
    zone(s, x, 1.42, 3.86, 0.05, fond=BLEU)
    texte(s, x + 0.22, 1.60, 3.4, 0.34, titre, taille=12.5, gras=True, couleur=NAVY)
    texte(s, x + 0.22, 1.94, 3.4, 0.28, prod, taille=9.5, couleur=GRIS)
    texte(s, x + 0.22, 2.20, 3.4, 0.28, lic, taille=9, gras=True, couleur=BLEU)
    texte(s, x + 0.22, 2.58, 3.45, 1.0, infos, taille=10.5, couleur=GRIS, interligne=1.35)

texte(s, 0.6, 3.95, 6.0, 0.35, "Ce que la donnée impose de traiter", taille=14,
      gras=True, couleur=NAVY)
puces(s, 0.6, 4.38, 6.05, 2.4, [
    ("Encodages mélangés (UTF-8 et latin-1) dans un même millésime", 0),
    ("Deux orthographes de fichier selon l'année (caract… / carcteristiques…)", 0),
    ("Dérive de schéma : la clé devient Accident_Id en 2022", 0),
    ("3 731 accidents sans commune résolue (codes vides, fusions)", 0),
], taille=11.5)

zone(s, 6.95, 4.05, 5.8, 1.92, fond=RGBColor(0xFD, 0xF2, 0xF2), bord=RGBColor(0xF0, 0xB8, 0xB8))
texte(s, 7.20, 4.20, 5.3, 0.3, "LA RUPTURE DE 2019", taille=10.5, gras=True, couleur=ROUGE)
texte(s, 7.20, 4.52, 5.35, 0.95,
      ["Depuis 2019, catu ne code plus la catégorie d'usager mais le rôle",
       "(1 conducteur · 2 passager · 3 piéton).",
       "La catégorie de véhicule est dans catv, fichier vehicules."],
      taille=11, couleur=GRIS, interligne=1.3)
texte(s, 7.20, 5.52, 5.35, 0.35, "→ jointure (Num_Acc, num_veh) : 100 % des usagers résolus",
      taille=10.5, gras=True, couleur=NAVY)


# =====================================================================
# 3. MODELE
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Modèle en constellation",
       "2. Modélisation — trois grains irréductibles, trois faits, sept dimensions conformes", "3/5")
pied(s)

s.shapes.add_picture(str(IMG / "00_modele_slide.png"), Inches(0.87), Inches(1.18),
                     width=Inches(11.6))


# =====================================================================
# 4. ETL ET RESULTATS
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "ETL rejouable, résultats contrôlés", "3. Chaîne de traitement et premiers résultats", "4/5")
pied(s)

s.shapes.add_picture(str(IMG / "01_annuel.png"), Inches(0.55), Inches(1.28), width=Inches(5.15))
s.shapes.add_picture(str(IMG / "02_modes.png"), Inches(0.55), Inches(3.95), width=Inches(5.15))

x0 = 6.05
for i, (val, lib, coul) in enumerate([
    ("893 197", "lignes chargées\nen 2 min 40 s", NAVY),
    ("55", "lignes rejetées,\nidentifiées et motivées", ROUGE),
    ("0", "écart de réconciliation\nsur les 16 445 tués", BLEU),
]):
    kpi(s, x0 + i * 2.28, 1.30, 2.12, val, lib, coul, h=1.18)

texte(s, 6.05, 2.72, 6.7, 0.3, "Ce que l'ETL garantit", taille=13.5, gras=True, couleur=NAVY)
puces(s, 6.05, 3.08, 6.75, 2.35, [
    ("Rejouable : TRUNCATE + COPY, option --reinit ; deux exécutions = mêmes volumes", 0),
    ("Dimensions chargées avant les faits, clés de substitution, contraintes FK actives", 0),
    ("Nettoyage : doublons, encodages, dates invalides, codes manquants", 0),
    ("Traçabilité : table etl_run (volumes, durée, statut) et table rejet (motif, clé)", 0),
    ("Contrôle intégré : réconciliation accidents ↔ usagers sur les tués", 0),
    ("Périmètre : 101 départements, collectivités d'outre-mer exclues des taux", 0),
], taille=11.4)

zone(s, 6.05, 5.28, 6.75, 1.12, fond=CLAIR)
texte(s, 6.25, 5.42, 6.4, 0.86, [
    "2019 : 58 840 accidents / 3 498 tués   ·   2023 : 54 822 / 3 398",
    "Le niveau de 2023 reste proche de 2019 : la baisse de 2020 était conjoncturelle.",
], taille=10.4, couleur=GRIS, interligne=1.5)


# =====================================================================
# 5. DEMO ET SUITE
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Démonstration et suite du projet", "4. Ce qui fonctionne aujourd'hui, ce qui reste", "5/5")
pied(s)

zone(s, 0.6, 1.32, 6.35, 1.98, fond=BLEU)
texte(s, 0.88, 1.48, 5.8, 0.32, "DÉMONSTRATION EN DIRECT", taille=10.5, gras=True,
      couleur=RGBColor(0xCF, 0xE4, 0xF7))
texte(s, 0.88, 1.80, 5.8, 0.5, "localhost:3000/d/p2-accidents", taille=21, gras=True, couleur=BLANC)
texte(s, 0.88, 2.34, 5.85, 0.85, [
    "11 panneaux · 2 filtres (année, mode) · accès anonyme en lecture seule",
    "5 indicateurs sur les axes temps, géographie, mode et conditions",
], taille=10.5, couleur=RGBColor(0xE3, 0xEF, 0xF9), interligne=1.4)

texte(s, 0.6, 3.62, 6.2, 0.3, "Déjà livré", taille=13.5, gras=True, couleur=NAVY)
puces(s, 0.6, 3.98, 6.25, 2.2, [
    ("Entrepôt opérationnel : 3 faits, 7 dimensions, 10 vues d'analyse", 0),
    ("ETL rejouable et journalisé, 55 rejets tracés", 0),
    ("Tableau de bord provisionné par fichier (versionné dans le dépôt)", 0),
    ("Validation : 10/10 requêtes OK en SQL direct et via l'API Grafana", 0),
], taille=10.8)

s.shapes.add_picture(str(IMG / "03_taux_2023.png"), Inches(7.25), Inches(1.32), width=Inches(5.45))
texte(s, 7.25, 4.30, 5.45, 0.24,
      "Lozère, Cher, Jura : faibles effectifs, taux instables — population millésimée à venir.",
      taille=8.8, couleur=GRIS)

zone(s, 7.25, 4.66, 5.45, 1.40, fond=CLAIR)
texte(s, 7.48, 4.78, 5.0, 0.3, "RESTE À FAIRE", taille=10.5, gras=True, couleur=BLEU)
puces(s, 7.48, 5.08, 5.05, 0.95, [
    ("Rapport ≤ 10 pages — 4 décembre", 0),
    ("Populations légales millésimées INSEE (fiabiliser les taux)", 1),
    ("Tests de non-régression automatisés", 1),
    ("Captures d'écran du dashboard pour le rapport", 1),
], taille=9.8, interligne=1.0)

prs.save(OUT)
print(f"  {OUT.relative_to(ROOT)}  ({len(prs.slides)} slides)")
