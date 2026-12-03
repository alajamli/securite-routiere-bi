# -*- coding: utf-8 -*-
"""
Genere le support de soutenance finale (12 slides, 16:9).
Sortie : docs/soutenance_finale.pptx

Usage : python etl/93_soutenance.py
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "docs" / "img"
OUT = ROOT / "docs" / "soutenance_finale.pptx"

NAVY = RGBColor(0x1F, 0x3B, 0x5C)
BLEU = RGBColor(0x2B, 0x6C, 0xB0)
ROUGE = RGBColor(0xC5, 0x30, 0x30)
VERT = RGBColor(0x2E, 0x7D, 0x4F)
GRIS = RGBColor(0x4A, 0x55, 0x68)
CLAIR = RGBColor(0xE9, 0xF1, 0xFA)
BLANC = RGBColor(0xFF, 0xFF, 0xFF)
TENDRE = RGBColor(0xFD, 0xF2, 0xF2)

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
    texte(slide, 0.6, 0.10, 9.9, 0.58, titre, taille=24, gras=True, couleur=BLANC,
          ancre=MSO_ANCHOR.MIDDLE)
    if surtitre:
        texte(slide, 0.62, 0.67, 9.9, 0.28, surtitre, taille=11,
              couleur=RGBColor(0xB9, 0xCC, 0xE0))
    if numero:
        texte(slide, W - 1.25, 0.30, 0.65, 0.4, numero, taille=13, gras=True,
              couleur=RGBColor(0xB9, 0xCC, 0xE0), align=PP_ALIGN.RIGHT)


def pied(slide, txt="Projet BI — IITWM 2026-2027 — Thème P2 : sécurité routière"):
    zone(slide, 0.6, 7.02, W - 1.2, 0.012, fond=RGBColor(0xD5, 0xDF, 0xE8))
    texte(slide, 0.6, 7.10, 9.5, 0.3, txt, taille=9, couleur=RGBColor(0x8A, 0x99, 0xAB))


def kpi(slide, x, y, w, valeur, libelle, couleur=NAVY, h=1.12):
    zone(slide, x, y, w, h, fond=CLAIR)
    zone(slide, x, y, 0.055, h, fond=couleur)
    texte(slide, x + 0.16, y + 0.11, w - 0.24, 0.52, valeur, taille=23, gras=True, couleur=couleur)
    texte(slide, x + 0.16, y + 0.66, w - 0.24, 0.40, libelle, taille=9.5, couleur=GRIS)


# =====================================================================
# 1. TITRE
# =====================================================================
s = prs.slides.add_slide(VIDE)
zone(s, 0, 0, W, H, fond=NAVY)
zone(s, 0, 0, 0.24, H, fond=ROUGE)
zone(s, 7.9, 1.05, 0.02, 5.3, fond=RGBColor(0x3C, 0x5A, 0x7C))

texte(s, 0.95, 1.05, 6.6, 0.4, "PROJET DÉCISIONNEL  ·  SOUTENANCE",
      taille=12, gras=True, couleur=RGBColor(0xB9, 0xCC, 0xE0))
texte(s, 0.95, 1.50, 6.9, 2.2, ["Sécurité routière", "en France"],
      taille=44, gras=True, couleur=BLANC, interligne=0.95)
zone(s, 0.98, 3.20, 1.6, 0.05, fond=ROUGE)
texte(s, 0.95, 3.45, 6.6, 0.5, "De la donnée ouverte au tableau de bord décisionnel",
      taille=16, couleur=RGBColor(0xD6, 0xE3, 0xEF))
texte(s, 0.95, 4.10, 6.7, 1.1,
      ["Accidents corporels BAAC 2019-2023  +  référentiel géographique et population",
       "PostgreSQL 16  ·  Python  ·  Grafana 11"],
      taille=11.5, couleur=RGBColor(0xB9, 0xCC, 0xE0), interligne=1.5)

texte(s, 0.95, 6.05, 6.6, 0.9,
      ["Ala Jamli   ·   Mohamed Dhia Khammar",
       "IITWM 2026-2027  ·  décembre 2026"],
      taille=11, couleur=RGBColor(0x93, 0xAA, 0xC4), interligne=1.4)

zone(s, 8.35, 1.35, 4.1, 4.35, fond=RGBColor(0x27, 0x47, 0x6D))
texte(s, 8.68, 1.58, 3.5, 0.35, "LA PROBLÉMATIQUE", taille=10.5, gras=True,
      couleur=RGBColor(0xFC, 0x81, 0x81))
texte(s, 8.68, 1.96, 3.45, 2.6,
      ["Les fichiers BAAC sont annuels, hétérogènes et sans lien avec la démographie.",
       "Aucun ne répond directement à :",
       "« Où et sur quels modes le risque est-il le plus élevé, rapporté à la population ? »"],
      taille=12, couleur=BLANC, interligne=1.35)
zone(s, 8.68, 4.86, 3.45, 0.012, fond=RGBColor(0x44, 0x63, 0x86))
texte(s, 8.68, 5.02, 3.45, 0.35, "→ 5 questions · 4 axes d'analyse",
      taille=11.5, gras=True, couleur=RGBColor(0xFC, 0x81, 0x81))
texte(s, 8.68, 5.34, 3.45, 0.32, "temps · géographie · mode · conditions",
      taille=9.5, couleur=RGBColor(0x93, 0xAA, 0xC4))

# =====================================================================
# 2. PROBLÈME ET QUESTIONS
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Cinq questions, quatre axes", "1. Le problème traité", "2/12")
pied(s)

texte(s, 0.6, 1.30, 5.9, 0.35, "Ce que la donnée brute ne permet pas", taille=13.5,
      gras=True, couleur=NAVY)
puces(s, 0.6, 1.72, 5.85, 2.6, [
    ("Quatre fichiers par année (caractéristiques, lieux, véhicules, usagers), en CSV plats", 0),
    ("Aucune clé vers la population : impossible de comparer un département à un autre", 0),
    ("Format qui change en 2019 : rupture de continuité des séries", 0),
    ("273 226 accidents et 619 971 usagers à réconcilier", 0),
], taille=11.4)

texte(s, 0.6, 4.42, 5.9, 0.35, "Ce que le projet doit rendre possible", taille=13.5,
      gras=True, couleur=NAVY)
texte(s, 0.6, 4.84, 5.85, 1.6,
      ["Répondre aux cinq questions par des indicateurs calculés une seule fois, "
       "dans la base, et comparables sur le temps, la géographie, le mode de déplacement "
       "et les conditions de circulation."],
      taille=11.4, couleur=GRIS, interligne=1.35)

zone(s, 6.75, 1.30, 0.03, 5.3, fond=RGBColor(0xD5, 0xDF, 0xE8))

questions = [
    ("Q1", "L'insécurité routière baisse-t-elle vraiment depuis 2019 ?"),
    ("Q2", "Quelle est la létalité d'un accident ?"),
    ("Q3", "Quels modes de déplacement paient le plus lourd tribut ?"),
    ("Q4", "Où se concentre le risque, une fois la population prise en compte ?"),
    ("Q5", "À quelles heures et dans quelles conditions roule-t-on le plus dangereusement ?"),
]
for i, (q, lib) in enumerate(questions):
    y = 1.34 + i * 1.06
    zone(s, 7.05, y, 0.62, 0.62, fond=NAVY if i % 2 == 0 else BLEU)
    texte(s, 7.05, y + 0.16, 0.62, 0.32, q, taille=13, gras=True, couleur=BLANC,
          align=PP_ALIGN.CENTER)
    texte(s, 7.85, y + 0.04, 4.85, 0.62, lib, taille=11.5, couleur=GRIS, interligne=1.15)

# =====================================================================
# 3. SOURCES
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Des sources ouvertes, mais pas propres", "2. Sources et qualité des données", "3/12")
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
    zone(s, x, 1.38, 3.86, 2.22, fond=CLAIR)
    zone(s, x, 1.38, 3.86, 0.05, fond=BLEU)
    texte(s, x + 0.22, 1.56, 3.4, 0.34, titre, taille=12.5, gras=True, couleur=NAVY)
    texte(s, x + 0.22, 1.90, 3.4, 0.28, prod, taille=9.5, couleur=GRIS)
    texte(s, x + 0.22, 2.16, 3.4, 0.28, lic, taille=9, gras=True, couleur=BLEU)
    texte(s, x + 0.22, 2.54, 3.45, 0.95, infos, taille=10.5, couleur=GRIS, interligne=1.35)

texte(s, 0.6, 3.86, 6.0, 0.32, "Ce que la donnée impose de traiter", taille=13.5,
      gras=True, couleur=NAVY)
puces(s, 0.6, 4.26, 6.05, 2.4, [
    ("Encodages mélangés (UTF-8 et latin-1) dans un même millésime", 0),
    ("Deux orthographes de fichier selon l'année (caract… / carcteristiques…)", 0),
    ("Dérive de schéma : la clé devient Accident_Id en 2022", 0),
    ("3 731 accidents sans commune résolue (codes vides, fusions)", 0),
    ("Immatriculations exclues : données personnelles", 0),
], taille=11.2)

zone(s, 6.95, 3.94, 5.8, 2.06, fond=TENDRE, bord=RGBColor(0xF0, 0xB8, 0xB8))
texte(s, 7.20, 4.10, 5.3, 0.3, "LA RUPTURE DE 2019", taille=10.5, gras=True, couleur=ROUGE)
texte(s, 7.20, 4.42, 5.35, 0.95,
      ["Depuis 2019, catu ne code plus la catégorie d'usager mais le rôle",
       "(1 conducteur · 2 passager · 3 piéton).",
       "La catégorie de véhicule est dans catv, fichier vehicules."],
      taille=10.8, couleur=GRIS, interligne=1.3)
texte(s, 7.20, 5.48, 5.35, 0.4, "→ jointure (Num_Acc, num_veh) : 100 % des usagers résolus",
      taille=10.5, gras=True, couleur=NAVY)

# =====================================================================
# 4. ARCHITECTURE
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Une chaîne complète, sans droits administrateur", "3. Architecture technique", "4/12")
pied(s)

blocs = [
    ("SOURCES", "18 CSV + 3 JSON", ["BAAC 2019-2023", "référentiel géo", "population"], BLEU),
    ("ETL", "Python 3.13", ["01_download.py", "02_etl.py", "nettoyage + contrôles"], NAVY),
    ("ENTREPÔT", "PostgreSQL 16.4", ["3 faits · 7 dimensions", "10 vues ROLAP", "rejets + journal"], NAVY),
    ("RESTITUTION", "Grafana 11.3", ["11 panneaux", "2 filtres globaux", "accès anonyme"], BLEU),
]
for i, (titre, sous, lignes, coul) in enumerate(blocs):
    x = 0.6 + i * 3.22
    zone(s, x, 1.45, 2.92, 2.55, fond=CLAIR)
    zone(s, x, 1.45, 2.92, 0.05, fond=coul)
    texte(s, x + 0.2, 1.62, 2.5, 0.3, titre, taille=10, gras=True, couleur=coul)
    texte(s, x + 0.2, 1.94, 2.5, 0.36, sous, taille=13, gras=True, couleur=NAVY)
    texte(s, x + 0.2, 2.42, 2.55, 1.4, lignes, taille=9.8, couleur=GRIS, interligne=1.4)
    if i < 3:
        texte(s, x + 2.96, 2.45, 0.3, 0.4, "→", taille=18, gras=True, couleur=RGBColor(0x9A, 0xAB, 0xBE))

texte(s, 0.6, 4.30, 6.0, 0.32, "Contraintes tenues", taille=13.5, gras=True, couleur=NAVY)
puces(s, 0.6, 4.70, 5.9, 2.2, [
    ("Aucun droit administrateur : binaires portables, processus utilisateur", 0),
    ("Ports non standard (5434 / 3000) pour cohabiter avec l'existant", 0),
    ("Tableau de bord et source de données provisionnés par YAML", 0),
], taille=11.2)

zone(s, 6.95, 4.30, 5.8, 1.85, fond=RGBColor(0xF3, 0xF7, 0xFB), bord=RGBColor(0xC9, 0xD9, 0xEA))
texte(s, 7.20, 4.46, 5.3, 0.3, "POURQUOI CETTE ARCHITECTURE", taille=10.5, gras=True, couleur=BLEU)
texte(s, 7.20, 4.80, 5.3, 1.7,
      ["La couche sémantique n'existe pas dans Grafana : les définitions métier sont donc "
       "isolées dans des vues SQL. Le tableau de bord ne contient aucun calcul, ce qui garantit "
       "que le chiffre affiché est exactement celui qui est contrôlé."],
      taille=10.6, couleur=GRIS, interligne=1.35)

# =====================================================================
# 5. MODELE
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Constellation : trois grains irréductibles",
       "4. Modélisation — 3 tables de faits, 7 dimensions conformes", "5/12")
pied(s)
s.shapes.add_picture(str(IMG / "00_modele_slide.png"), Inches(0.87), Inches(1.20),
                     width=Inches(11.6))

# =====================================================================
# 6. JUSTIFICATION
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Pourquoi ces faits, pourquoi ces dimensions",
       "5. Justification du modèle — quatre critères appliqués dans l'ordre", "6/12")
pied(s)

criteres = [
    ("1", "Processus mesurable",
     "Un fait = un processus de gestion. L'accident, la victime et la démographie communale "
     "sont trois processus distincts, chacun porteur de mesures propres."),
    ("2", "Grain déclarable",
     "1 ligne = 1 accident / 1 usager / 1 commune × 1 an. Aucun des trois grains ne peut se "
     "déduire des autres : c'est ce qui impose trois tables de faits."),
    ("3", "Mesures additives",
     "Les mesures d'accidents s'additionnent sur tous les axes ; l'âge reste un attribut "
     "non additif ; la population est semi-additive (sommable dans l'espace, pas dans le temps)."),
    ("4", "Axe non redondant",
     "Une dimension n'est retenue que si elle apporte un axe absent : dim_heure parce que "
     "dim_temps s'arrête au jour ; dim_conditions regroupe cinq drapeaux en une dimension junk."),
]
for i, (num, titre, txt) in enumerate(criteres):
    x = 0.6 + (i % 2) * 6.15
    y = 1.40 + (i // 2) * 1.86
    zone(s, x, y, 5.95, 1.62, fond=CLAIR)
    zone(s, x, y, 0.05, 1.62, fond=NAVY)
    texte(s, x + 0.25, y + 0.12, 0.4, 0.4, num, taille=20, gras=True, couleur=ROUGE)
    texte(s, x + 0.70, y + 0.16, 5.0, 0.32, titre, taille=13, gras=True, couleur=NAVY)
    texte(s, x + 0.70, y + 0.55, 5.05, 0.98, txt, taille=10.2, couleur=GRIS, interligne=1.28)

texte(s, 0.6, 5.55, 12.1, 0.32,
      "Résultat : temps · heure · géographie (SCD2) · conditions · rôle · mode · gravité",
      taille=11.5, gras=True, couleur=NAVY)
texte(s, 0.6, 5.94, 12.1, 0.6,
      ["La constellation n'est pas un choix esthétique : une étoile unique aurait soit dupliqué les accidents "
       "sur chaque usager (sur-comptage des tués), soit supprimé la population — donc la question Q4."],
      taille=10.4, couleur=GRIS, interligne=1.3)

# =====================================================================
# 7. INDICATEURS
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Dix indicateurs, définis une seule fois", "6. Indicateurs — 10 vues SQL, aucun calcul dans le dashboard", "7/12")
pied(s)

rows = [
    ("Q1", "accidents, tués et blessés par an", "v_kpi_annee"),
    ("Q1", "évolution mensuelle", "v_accidents_mois"),
    ("Q2", "taux de gravité (tués / accidents)", "v_kpi_annee"),
    ("Q3", "usagers et tués par mode", "v_usagers_mode"),
    ("Q3", "usagers par rôle", "v_usagers_role"),
    ("Q4", "tués pour 100 000 habitants", "v_taux_100k"),
    ("Q4", "accidents par département", "v_accidents_departement"),
    ("Q5", "part des accidents de nuit", "v_part_nuit"),
    ("Q5", "accidents par heure et par jour", "v_heatmap_heure_jour"),
    ("Q2", "gravité croisée avec l'âge", "v_gravite_age"),
]
shp = s.shapes.add_table(len(rows) + 1, 3, Inches(0.6), Inches(1.30), Inches(7.6), Inches(4.9))
tbl = shp.table
tbl.columns[0].width = Inches(0.75)
tbl.columns[1].width = Inches(4.55)
tbl.columns[2].width = Inches(2.30)
for j, entete_txt in enumerate(["#", "Indicateur", "Vue SQL"]):
    c = tbl.cell(0, j)
    c.text = entete_txt
    c.vertical_anchor = MSO_ANCHOR.MIDDLE
    c.fill.solid()
    c.fill.fore_color.rgb = NAVY
    p = c.text_frame.paragraphs[0]
    p.runs[0].font.size = Pt(9.5)
    p.runs[0].font.bold = True
    p.runs[0].font.color.rgb = BLANC
    p.runs[0].font.name = POLICE
for i, (q, lib, vue) in enumerate(rows, start=1):
    for j, val in enumerate([q, lib, vue]):
        c = tbl.cell(i, j)
        c.text = ""
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = c.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = val
        r.font.size = Pt(9.0 if j else 8.8)
        r.font.name = POLICE
        r.font.bold = j == 0
        r.font.color.rgb = ROUGE if j == 0 else (BLEU if j == 2 else GRIS)
        c.fill.solid()
        c.fill.fore_color.rgb = CLAIR if i % 2 else BLANC
        c.margin_left = Inches(0.08)
        c.margin_right = Inches(0.05)
        c.margin_top = Inches(0.02)
        c.margin_bottom = Inches(0.02)

kpi(s, 8.55, 1.30, 4.2, "273 226", "accidents corporels 2019-2023", NAVY, h=1.05)
kpi(s, 8.55, 2.48, 4.2, "16 445", "personnes tuées", ROUGE, h=1.05)
kpi(s, 8.55, 3.66, 4.2, "6,02 %", "taux de gravité moyen", BLEU, h=1.05)
kpi(s, 8.55, 4.84, 4.2, "13,1 %", "des accidents ont lieu de nuit", GRIS, h=1.05)

texte(s, 8.55, 6.02, 4.2, 0.6,
      "Chaque indicateur répond à une question identifiée et se lit sur les quatre axes.",
      taille=9.6, couleur=GRIS, interligne=1.25)

# =====================================================================
# 8. RESULTATS
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Ce que disent les données", "7. Résultats — 2019-2023", "8/12")
pied(s)

s.shapes.add_picture(str(IMG / "01_annuel.png"), Inches(0.55), Inches(1.30), width=Inches(5.3))
s.shapes.add_picture(str(IMG / "02_modes.png"), Inches(0.55), Inches(4.00), width=Inches(5.0))

x0 = 6.45
puces(s, x0, 1.35, 6.3, 2.3, [
    ("2019 → 2023 : −6,8 % d'accidents, mais −2,9 % de tués seulement", 0),
    ("La létalité augmente : 5,94 % en 2019, 6,20 % en 2023", 0),
    ("2020 : année de rupture conjoncturelle (−18,8 %), effacée dès 2021", 0),
], taille=10.8)

zone(s, x0, 3.10, 6.35, 1.30, fond=TENDRE, bord=RGBColor(0xF0, 0xB8, 0xB8))
texte(s, x0 + 0.22, 3.22, 5.9, 0.28, "LE POINT CLÉ", taille=9.5, gras=True, couleur=ROUGE)
texte(s, x0 + 0.22, 3.50, 5.95, 0.85,
      ["Le piéton est le mode le plus létal par usager impliqué (5,1 %), devant le deux-roues "
       "motorisé (3,7 %) et le vélo (3,8 %) : le volume et le risque ne se confondent pas."],
      taille=10.2, couleur=GRIS, interligne=1.3)

kpi(s, x0, 4.60, 2.02, "7 916", "tués en véhicule léger", NAVY, h=0.98)
kpi(s, x0 + 2.16, 4.60, 2.02, "3 847", "tués en deux-roues", ROUGE, h=0.98)
kpi(s, x0 + 4.32, 4.60, 2.02, "2 430", "piétons tués", BLEU, h=0.98)

texte(s, x0, 5.78, 6.3, 0.9,
      ["En 2023, les taux les plus élevés concernent des départements ruraux peu peuplés "
       "(Lozère 14,4 ; Cher 13,7) : à interpréter avec prudence sur les faibles effectifs."],
      taille=10.0, couleur=GRIS, interligne=1.3)

# =====================================================================
# 9. DASHBOARD
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Un tableau de bord, une question par visuel", "8. Restitution — 11 panneaux, 2 filtres", "9/12")
pied(s)

s.shapes.add_picture(str(IMG / "10_dashboard_haut.png"), Inches(0.6), Inches(1.22),
                     width=Inches(12.1))

cartes2 = [
    ("1 visuel = 1 question", "chaque panneau renvoie à Q1…Q5 ; aucun graphique décoratif"),
    ("2 filtres multi-valeurs", "année et mode de déplacement, propagés à tous les panneaux"),
    ("Prêt pour la démonstration", "accès Viewer anonyme ; provisioning YAML au démarrage"),
]
for i, (titre, txt) in enumerate(cartes2):
    x = 0.6 + i * 4.12
    zone(s, x, 5.50, 3.86, 1.15, fond=CLAIR)
    zone(s, x, 5.50, 0.05, 1.15, fond=BLEU)
    texte(s, x + 0.22, 5.59, 3.45, 0.3, titre, taille=10.5, gras=True, couleur=NAVY)
    texte(s, x + 0.22, 5.92, 3.5, 0.7, txt, taille=9.4, couleur=GRIS, interligne=1.25)

texte(s, 0.6, 6.72, 12.1, 0.26, "localhost:3000/d/p2-accidents", taille=10, gras=True, couleur=BLEU)

# =====================================================================
# 10. ETL
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Un chargement rejouable et contrôlé", "9. Chaîne ETL — 2 min 40 s pour reconstruire l'entrepôt", "10/12")
pied(s)

for i, (val, lib, coul) in enumerate([
    ("893 197", "lignes chargées\ndans les faits", NAVY),
    ("55", "lignes rejetées,\nidentifiées et motivées", ROUGE),
    ("0", "écart de réconciliation\nsur les 16 445 tués", VERT),
]):
    kpi(s, 0.6 + i * 2.28, 1.32, 2.12, val, lib, coul, h=1.20)

texte(s, 0.6, 2.82, 6.7, 0.32, "Ce que l'ETL garantit", taille=13.5, gras=True, couleur=NAVY)
puces(s, 0.6, 3.20, 6.75, 2.6, [
    ("Rejouable : TRUNCATE + COPY ; deux exécutions donnent les mêmes volumes", 0),
    ("Dimensions chargées avant les faits, clés de substitution, FK actives", 0),
    ("Nettoyage : doublons, encodages, dates invalides, codes manquants", 0),
    ("Traçabilité : etl_run (volumes, durée, statut) et rejet (clé, motif, valeur)", 0),
    ("Contrôle intégré : réconciliation accidents ↔ usagers sur les tués", 0),
], taille=10.9)

zone(s, 7.45, 1.32, 5.3, 4.45, fond=RGBColor(0xF3, 0xF7, 0xFB), bord=RGBColor(0xC9, 0xD9, 0xEA))
texte(s, 7.68, 1.48, 4.9, 0.3, "LES CINQ ÉTAPES", taille=10, gras=True, couleur=BLEU)
etapes = [
    ("1", "extraction", "18 CSV + 3 JSON, typage, encodage"),
    ("2", "nettoyage", "doublons, manquants, formats, codes INSEE"),
    ("3", "dimensions", "7 dimensions, dont dim_geo en SCD2"),
    ("4", "faits", "clés de substitution, chargement COPY"),
    ("5", "contrôles", "réconciliation + journalisation"),
]
for i, (n, t, d) in enumerate(etapes):
    y = 1.86 + i * 0.76
    texte(s, 7.68, y, 0.3, 0.3, n, taille=10.5, gras=True, couleur=ROUGE)
    texte(s, 8.02, y - 0.02, 4.55, 0.28, t, taille=10.2, gras=True, couleur=NAVY)
    texte(s, 8.02, y + 0.24, 4.55, 0.28, d, taille=8.8, couleur=GRIS)

texte(s, 7.45, 5.95, 5.3, 0.5,
      "Une ligne écartée n'est jamais perdue : elle est conservée avec son motif.",
      taille=9.6, gras=True, couleur=NAVY, interligne=1.2)

# =====================================================================
# 11. LIMITES
# =====================================================================
s = prs.slides.add_slide(VIDE)
entete(s, "Ce que le projet ne fait pas (encore)", "10. Limites assumées et perspectives", "11/12")
pied(s)

zone(s, 0.6, 1.32, 5.95, 0.42, fond=ROUGE)
texte(s, 0.85, 1.38, 5.5, 0.3, "LIMITES IDENTIFIÉES", taille=10.5, gras=True, couleur=BLANC)
puces(s, 0.6, 1.95, 5.95, 4.4, [
    ("Population constante : un seul millésime, le taux pour 100 000 hab. reste une approximation", 0),
    ("SCD2 en place mais sans changement de version : un seul référentiel chargé", 0),
    ("3 731 accidents sans commune : exclus des analyses géographiques", 0),
    ("Pas de carte : ni plugin de rendu ni tuiles disponibles hors ligne", 0),
], taille=10.8)

zone(s, 6.95, 1.32, 5.8, 0.42, fond=VERT)
texte(s, 7.20, 1.38, 5.3, 0.3, "PERSPECTIVES", taille=10.5, gras=True, couleur=BLANC)
puces(s, 6.95, 1.95, 5.8, 4.4, [
    ("Filtre géographique en cascade (région → département)", 0),
    ("Comparaison chiffrée N / N-1 sur chaque KPI", 0),
    ("Fait complémentaire sur les véhicules impliqués", 0),
    ("Chargement incrémental par année", 0),
], taille=10.8)

zone(s, 0.6, 4.05, 12.15, 0.012, fond=RGBColor(0xD5, 0xDF, 0xE8))
texte(s, 0.6, 4.25, 12.15, 0.3, "CE QUE LE JURY PEUT VÉRIFIER EN DIRECT",
      taille=11, gras=True, couleur=NAVY)
kpi(s, 0.6, 4.68, 3.86, "10/10", "requêtes rejouées en SQL et via l'API Grafana", NAVY, h=1.34)
kpi(s, 4.75, 4.68, 3.86, "0", "écart de réconciliation sur les 16 445 tués", VERT, h=1.34)
kpi(s, 8.90, 4.68, 3.85, "2 min 40 s", "pour reconstruire tout l'entrepôt de zéro", ROUGE, h=1.34)

# =====================================================================
# 12. CONCLUSION
# =====================================================================
s = prs.slides.add_slide(VIDE)
zone(s, 0, 0, W, H, fond=NAVY)
zone(s, 0, 0, 0.24, H, fond=ROUGE)
texte(s, 0.95, 1.10, 11.4, 0.4, "CONCLUSION", taille=12, gras=True,
      couleur=RGBColor(0xB9, 0xCC, 0xE0))
texte(s, 0.95, 1.60, 11.4, 0.7, "Une chaîne décisionnelle complète et rejouable",
      taille=30, gras=True, couleur=BLANC)
zone(s, 0.98, 2.46, 1.6, 0.05, fond=ROUGE)

messages = [
    ("Des données ouvertes à la décision",
     "sources vérifiées, entrepôt modélisé, 273 226 accidents et 16 445 tués exploitables"),
    ("Un modèle justifié, pas imposé",
     "trois grains irréductibles, sept dimensions conformes, SCD2 sur la géographie"),
    ("Des chiffres contrôlés",
     "réconciliation à zéro écart, 10/10 requêtes validées en SQL et via l'API"),
]
for i, (t, d) in enumerate(messages):
    y = 2.80 + i * 1.18
    zone(s, 0.95, y + 0.10, 0.06, 0.62, fond=RGBColor(0xFC, 0x81, 0x81))
    texte(s, 1.22, y, 6.2, 0.34, t, taille=13.5, gras=True, couleur=BLANC)
    texte(s, 1.22, y + 0.34, 6.2, 0.42, d, taille=10, couleur=RGBColor(0xB9, 0xCC, 0xE0))

zone(s, 8.05, 2.70, 4.4, 2.9, fond=RGBColor(0x27, 0x47, 0x6D))
texte(s, 8.35, 2.92, 3.8, 0.3, "MERCI DE VOTRE ATTENTION", taille=10, gras=True,
      couleur=RGBColor(0xFC, 0x81, 0x81))
texte(s, 8.35, 3.30, 3.8, 1.2, ["Questions ?", "Démonstration en direct :",
                                "localhost:3000/d/p2-accidents"],
      taille=12, couleur=BLANC, interligne=1.5)
texte(s, 8.35, 5.02, 3.8, 0.4, "Ala Jamli · Mohamed Dhia Khammar", taille=9.5,
      couleur=RGBColor(0x93, 0xAA, 0xC4))

prs.save(OUT)
print(f"  {OUT.relative_to(ROOT)}  ({len(prs.slides)} slides)")
