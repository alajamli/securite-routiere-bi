# -*- coding: utf-8 -*-
"""
Genere le rapport de projet (DOCX) a partir des chiffres reels de l'entrepot.
Sortie : docs/rapport_p2_securite_routiere.docx  (export PDF via Word ensuite)
"""
import os
import json
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "docs", "img")
OUT = os.path.join(ROOT, "docs", "rapport_p2_securite_routiere.docx")

# numeros de page du sommaire, injectes au 2e passage
PAGES = json.loads(os.environ.get("RAPPORT_PAGES", "{}"))

SOMMAIRE = [
    ("1", "1.  Contexte et problématique"),
    ("2", "2.  Sources de données"),
    ("3", "3.  Architecture technique"),
    ("4", "4.  Modèle dimensionnel"),
    ("5", "5.  Indicateurs et résultats"),
    ("6", "6.  Chaîne ETL"),
    ("7", "7.  Difficultés techniques et réponses"),
    ("8", "8.  Tableau de bord"),
    ("9", "9.  Validation"),
    ("10", "10.  Limites et perspectives"),
    ("11", "11.  Conclusion"),
    ("A", "Annexe A — Reproduire la chaîne"),
    ("B", "Annexe B — Calcul du taux pour 100 000 habitants"),
]

BLEU = RGBColor(0x1F, 0x3B, 0x63)
GRIS = RGBColor(0x60, 0x60, 0x60)
ACCENT = RGBColor(0xC0, 0x39, 0x2B)

doc = Document()

# ---------------------------------------------------------------- mise en page
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(1.8)
sec.bottom_margin = Cm(1.6)
sec.left_margin = Cm(2.0)
sec.right_margin = Cm(2.0)

st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(9.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
pf = st.paragraph_format
pf.space_before = Pt(0)
pf.space_after = Pt(3)
pf.line_spacing = 1.05

for name, size in (("Heading 1", 13), ("Heading 2", 10.5)):
    h = doc.styles[name]
    h.font.name = "Calibri"
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.color.rgb = BLEU
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(3)
    h.paragraph_format.keep_with_next = True


def shade(cell, hexa):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexa)
    tcPr.append(shd)


def _runs(p, text, size, bold=False, italic=False):
    """Rendu : **gras** et `code` (Consolas)."""
    def emit(chunk, is_bold, is_code):
        if not chunk:
            return
        r = p.add_run(chunk)
        r.font.size = Pt(size - 0.6 if is_code else size)
        r.font.bold = bold or is_bold
        r.font.italic = italic
        if is_code:
            r.font.name = "Consolas"
            r.font.color.rgb = RGBColor(0x2A, 0x2A, 0x2A)
        return r

    buf, b, c = "", False, False
    i = 0
    while i < len(text):
        if text.startswith("**", i):
            emit(buf, b, c)
            buf, b = "", not b
            i += 2
            continue
        if text[i] == "`":
            emit(buf, b, c)
            buf, c = "", not c
            i += 1
            continue
        buf += text[i]
        i += 1
    emit(buf, b, c)


def cell_text(cell, text, bold=False, size=8.5, color=None, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.space_before = Pt(1)
    if align is not None:
        p.alignment = align
    before = len(p.runs)
    _runs(p, str(text), size, bold)
    if color is not None:
        for r in p.runs[before:]:
            r.font.color.rgb = color


def table(headers, rows, widths, font=8.5, align_right=None):
    total = float(sum(widths))
    widths = [w * 17.0 / total for w in widths]
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tbl = t._tbl
    tblPr = tbl.tblPr
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for i, gc in enumerate(tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[i] * 567)))
    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for i, h in enumerate(headers):
        cell_text(hdr.cells[i], h, bold=True, size=font, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(hdr.cells[i], "1F3B63")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            al = WD_ALIGN_PARAGRAPH.RIGHT if (align_right and i in align_right) else None
            cell_text(cells[i], v, size=font, align=al)
        if ri % 2 == 1:
            for c in cells:
                shade(c, "EEF2F8")
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def para(text, size=9.5, bold=False, italic=False, align="justify", space_after=3):
    p = doc.add_paragraph()
    p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    p.paragraph_format.space_after = Pt(space_after)
    _runs(p, text, size, bold, italic)
    return p


def bullet(text, size=9.5):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.first_line_indent = Cm(-0.3)
    _runs(p, text, size)
    return p


_pic = [0]


def figure(fname, width_cm, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(1)
    p.add_run().add_picture(os.path.join(IMG, fname), width=Cm(width_cm))
    _pic[0] += 1
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(6)
    r = c.add_run("Figure %d — %s" % (_pic[0], caption))
    r.font.size = Pt(8)
    r.font.italic = True
    r.font.color.rgb = GRIS


def hr():
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "1F3B63")
    bdr.append(bottom)
    pPr.append(bdr)


# ---------------------------------------------------------------- pied de page
footer_p = sec.footer.paragraphs[0]
footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = footer_p.add_run("Projet BI — Sécurité routière en France (BAAC 2019-2023)  •  page ")
r.font.size = Pt(7.5)
r.font.color.rgb = GRIS

fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
run_el = OxmlElement("w:r")
rPr = OxmlElement("w:rPr")
sz = OxmlElement("w:sz")
sz.set(qn("w:val"), "15")
rPr.append(sz)
run_el.append(rPr)
fld.append(run_el)
footer_p._p.append(fld)

# ================================================================ PAGE DE GARDE
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(70)
r = p.add_run("IITWM 2026-2027  •  Cours de Business Intelligence")
r.font.size = Pt(10.5)
r.font.color.rgb = GRIS
r.alignment = WD_ALIGN_PARAGRAPH.CENTER if False else WD_ALIGN_PARAGRAPH.CENTER

t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_before = Pt(10)
t.paragraph_format.space_after = Pt(2)
r = t.add_run("Sécurité routière en France")
r.font.size = Pt(30)
r.font.bold = True
r.font.color.rgb = BLEU

t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_after = Pt(10)
r = t.add_run("Conception d'un entrepôt de données et d'un tableau de bord décisionnel")
r.font.size = Pt(13)
r.font.color.rgb = GRIS

hr()

t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_before = Pt(18)
r = t.add_run("Thème P2 — Accidents corporels de la circulation (BAAC 2019-2023) et population")
r.font.size = Pt(11)
r.font.bold = True

info = doc.add_table(rows=0, cols=2)
info.alignment = WD_TABLE_ALIGNMENT.CENTER
info.autofit = False
for k, v in [("Binôme", "Ala Jamli  •  Mohamed Dhia Khammar"),
             ("Périmètre", "France métropolitaine et DOM, 2019-2023"),
             ("Chaîne", "Sources ouvertes → ETL Python → PostgreSQL → Grafana"),
             ("Date de remise", "4 décembre 2026")]:
    cells = info.add_row().cells
    cell_text(cells[0], k, bold=True, size=9.5, color=BLEU)
    cell_text(cells[1], v, size=9.5)
    cells[0].width = Cm(4.2)
    cells[1].width = Cm(12.0)

doc.add_paragraph().paragraph_format.space_after = Pt(10)

box = doc.add_table(rows=1, cols=1)
box.style = "Table Grid"
c = box.rows[0].cells[0]
shade(c, "EEF2F8")
c.text = ""
p0 = c.paragraphs[0]
p0.paragraph_format.space_after = Pt(2)
r = p0.add_run("Résumé")
r.font.bold = True
r.font.size = Pt(10)
r.font.color.rgb = BLEU
p1 = c.add_paragraph()
p1.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
r = p1.add_run(
    "Ce projet construit une chaîne décisionnelle complète à partir des bases d'accidents corporels "
    "de la circulation publiées par l'ONISR, croisées avec le référentiel géographique et démographique "
    "de l'État. L'entrepôt repose sur un modèle en constellation (3 tables de faits, 7 dimensions) chargé "
    "par un ETL Python rejouable, et alimente un tableau de bord Grafana de 11 panneaux qui répond à cinq "
    "questions métier sur les axes temps, géographie, mode de déplacement et conditions de circulation."
)
r.font.size = Pt(9)

doc.add_paragraph().paragraph_format.space_after = Pt(4)

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Sommaire")
r.font.size = Pt(10.5)
r.font.bold = True
r.font.color.rgb = BLEU

toc = doc.add_table(rows=0, cols=2)
toc.autofit = False
for num, label in SOMMAIRE:
    cells = toc.add_row().cells
    cell_text(cells[0], label, size=9)
    cell_text(cells[1], PAGES.get(num, ""), size=9, align=WD_ALIGN_PARAGRAPH.RIGHT)
    cells[0].width = Cm(15.0)
    cells[1].width = Cm(1.4)

doc.add_paragraph().paragraph_format.space_after = Pt(10)

kf = doc.add_table(rows=2, cols=4)
kf.autofit = False
kf.alignment = WD_TABLE_ALIGNMENT.CENTER
chiffres = [("273 226", "accidents"), ("16 445", "personnes tuées"),
            ("3 / 7", "faits / dimensions"), ("11", "panneaux de bord")]
for i, (val, lib) in enumerate(chiffres):
    top = kf.rows[0].cells[i]
    bot = kf.rows[1].cells[i]
    top.text = ""
    p = top.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(val)
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = BLEU
    bot.text = ""
    p = bot.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(lib)
    r.font.size = Pt(8)
    r.font.color.rgb = GRIS
    top.width = Cm(4.1)
    bot.width = Cm(4.1)

doc.add_page_break()

# ================================================================ 1. CONTEXTE
doc.add_heading("1. Contexte et problématique", level=1)

para(
    "Chaque année, l'Observatoire national interministériel de la sécurité routière (ONISR) publie les "
    "bases d'accidents corporels de la circulation (BAAC). Ces données sont diffusées sous forme de fichiers "
    "plats, un jeu de quatre fichiers par année : caractéristiques de l'accident, lieux, véhicules impliqués "
    "et usagers. Elles ne sont reliées à aucune donnée de population et ne peuvent donc pas, en l'état, "
    "répondre à des questions simples de pilotage."
)

table(
    ["#", "Question métier", "Indicateur attendu"],
    [["Q1", "L'insécurité routière baisse-t-elle vraiment depuis 2019 ?", "accidents et tués par an"],
     ["Q2", "Quelle est la létalité d'un accident ?", "taux de gravité (tués / accidents)"],
     ["Q3", "Quels modes de déplacement paient le plus lourd tribut ?", "usagers et tués par mode"],
     ["Q4", "Où se concentre le risque, une fois la population prise en compte ?", "tués pour 100 000 habitants"],
     ["Q5", "À quelles heures et dans quelles conditions roule-t-on le plus dangereusement ?", "part de nuit, accidents par heure"]],
    [1.0, 10.0, 6.4],
)

para(
    "Le projet couvre la période 2019-2023, soit cinq années pleines et homogènes : depuis 2019, en effet, "
    "le format des BAAC a changé (la catégorie d'usager n'est plus portée par le fichier usagers mais par le "
    "fichier véhicules). Le périmètre retenu représente **273 226 accidents** et **619 971 usagers** impliqués, "
    "soit 16 445 personnes tuées, 95 257 blessés hospitalisés et 247 097 blessés légers."
)

# ================================================================ 2. SOURCES
doc.add_heading("2. Sources de données", level=1)

table(
    ["Source", "Contenu", "Période", "Volume", "Licence"],
    [["BAAC — ONISR / data.gouv.fr", "4 fichiers par an : caracteristiques, lieux, vehicules, usagers",
      "2019-2023", "18 CSV, 195 Mo, 1,65 M lignes lues", "Licence Ouverte 2.0"],
     ["geo.api.gouv.fr — Etalab", "communes, départements, régions", "snapshot 2026", "34 969 + 101 + 18 entités", "Etalab 2.0"],
     ["INSEE (via geo.api)", "population municipale", "snapshot 2026", "34 970 lignes chargées", "Licence Ouverte"]],
    [4.2, 5.0, 2.2, 3.4, 2.6],
)

para("**Qualité des sources.** Cinq anomalies ont été identifiées et traitées explicitement :")

table(
    ["Anomalie constatée", "Traitement appliqué"],
    [["Nom de fichier erroné dans la diffusion (`carcteristiques`)", "tolérance du chargeur sur le nom réel du fichier"],
     ["Colonne `immatricul` (données personnelles)", "colonne exclue du périmètre, jamais chargée"],
     ["Doublons de véhicules en 2019 (53) et 2022 (2)", "lignes rejetées et journalisées dans la table `rejet`"],
     ["Codes commune vides ou invalides (3 731 accidents)", "rattachés à `00000 / Commune inconnue`, exclus des taux"],
     ["Changement de sémantique de `catu` en 2019", "rôle lu dans `usagers`, catégorie de véhicule lue dans `vehicules`"]],
    [9.4, 8.0],
)

# ================================================================ 3. ARCHITECTURE
doc.add_heading("3. Architecture technique", level=1)

para(
    "La contrainte imposée était de travailler **sans droits administrateur**. Tous les composants sont donc "
    "des versions portables, exécutées en processus utilisateur, sur des ports non standard afin de cohabiter "
    "avec les installations déjà présentes sur le poste."
)

table(
    ["Couche", "Choix technique", "Justification"],
    [["Stockage", "PostgreSQL 16.4 portable, port 5434, base `dw_accidents`",
      "aucune installation système ; évite le port 5433 déjà occupé"],
     ["ETL", "Python 3.13, pandas, psycopg 3",
      "nettoyage explicite et testable ; chargement en masse par `COPY`"],
     ["Sémantique", "10 vues SQL (ROLAP)",
      "Grafana n'embarque pas de couche sémantique : les définitions métier vivent dans la base"],
     ["Restitution", "Grafana 11.3 portable, port 3000",
      "tableaux de bord web, provisioning par fichiers (as code)"]],
    [2.4, 6.4, 8.6],
)

# ================================================================ 4. MODELE
doc.add_heading("4. Modèle dimensionnel", level=1)

para(
    "Le modèle retenu est une **constellation**. Ce choix n'est pas esthétique : il découle de l'existence de "
    "trois processus de gestion à grains irréductibles. Un schéma en étoile unique aurait obligé soit à dupliquer "
    "chaque accident sur ses usagers — et donc à sur-compter les tués —, soit à renoncer à la population, donc à "
    "la question Q4. La constellation conserve trois grains exacts tout en partageant des dimensions conformes, "
    "ce qui autorise les analyses croisées sans jointure hasardeuse."
)

doc.add_heading("4.1 Critères de sélection des faits et des dimensions", level=2)

para(
    "La sélection n'a pas été guidée par le contenu des fichiers, mais par les questions métier. Quatre critères "
    "ont été appliqués, dans cet ordre : le fait doit porter un **processus de gestion** mesurable ; son **grain** "
    "doit pouvoir être déclaré sans ambiguïté ; ses **mesures** doivent être additives sur les axes d'analyse ; la "
    "dimension doit apporter un **axe non déjà couvert**, avec une cardinalité maîtrisée et un contenu suffisamment "
    "stable pour être partagé entre plusieurs faits (dimension conforme)."
)

table(
    ["Critère", "Application au projet"],
    [["Processus mesurable", "l'accident, la victime et la démographie communale sont trois processus distincts, "
                             "chacun porteur de mesures propres"],
     ["Grain déclarable", "1 accident / 1 usager / 1 commune × 1 an — aucun des trois ne peut se déduire des autres"],
     ["Additivité", "les mesures d'accidents s'additionnent sur tous les axes ; l'âge est conservé comme attribut "
                    "non additif ; la population est semi-additive"],
     ["Axe non redondant", "`dim_heure` est nécessaire parce que `dim_temps` s'arrête au jour ; `dim_conditions` "
                           "regroupe cinq drapeaux à faible cardinalité en une seule dimension junk"]],
    [4.2, 13.2],
)

doc.add_heading("4.2 Tables de faits", level=2)

table(
    ["Table de faits", "Grain déclaré", "Mesures", "Additivité"],
    [["`fait_accidents`", "1 ligne = 1 accident", "tués, blessés graves, blessés légers, indemnes, usagers, véhicules",
      "additives"],
     ["`fait_usagers`", "1 ligne = 1 usager impliqué", "âge, sexe, gravité (via dimension)",
      "âge non additif"],
     ["`fait_population`", "1 ligne = 1 commune × 1 an", "population",
      "semi-additive (espace seulement)"]],
    [3.2, 4.6, 7.0, 3.0],
)

figure("00_modele.png", 14.2, "Modèle en constellation : trois tables de faits et sept dimensions conformes")

doc.add_heading("4.3 Dimensions", level=2)

table(
    ["Dimension", "Hiérarchie / contenu", "Cardinalité"],
    [["`dim_temps`", "jour → semaine → mois → trimestre → année (+ week-end)", "1 826"],
     ["`dim_heure`", "heure → tranche horaire (nuit, matin, après-midi, soir)", "24"],
     ["`dim_geo`", "commune → département → région → France ; SCD type 2", "34 970"],
     ["`dim_conditions`", "junk : éclairage, météo, agglomération, intersection, voirie", "2 024"],
     ["`dim_mode`", "catégorie de véhicule (`catv`) → mode de déplacement", "41"],
     ["`dim_usager_cat`", "rôle : conducteur, passager, piéton", "4"],
     ["`dim_gravite`", "indemne, blessé léger, blessé hospitalisé, tué", "4"]],
    [3.4, 10.4, 3.2],
    align_right=[2],
)

doc.add_heading("4.4 Historisation et dimensions conformes", level=2)

para(
    "Deux points méritent d'être soulignés. D'une part, `dim_mode` est une dimension **construite** : le mode de "
    "déplacement n'existe dans aucune source, il résulte de la jointure usagers × véhicules sur `(Num_Acc, num_veh)`. "
    "D'autre part, `dim_geo` est historisée en **SCD type 2** (version, date de début, date de fin, indicateur de "
    "version courante, empreinte MD5 des attributs) : les fusions de communes sont fréquentes et un référentiel "
    "figé fausserait les analyses historiques."
)

# ================================================================ 5. INDICATEURS
doc.add_heading("5. Indicateurs et résultats", level=1)

para(
    "Les indicateurs sont définis une seule fois, dans des vues SQL, puis consommés par le tableau de bord. "
    "Cette séparation garantit que le chiffre affiché et le chiffre vérifié sont calculés par la même requête."
)

table(
    ["Question", "Indicateur", "Vue SQL"],
    [["Q1", "accidents, tués et blessés par an", "`v_kpi_annee`"],
     ["Q1", "évolution mensuelle des accidents et des tués", "`v_accidents_mois`"],
     ["Q2", "taux de gravité (tués / accidents)", "`v_kpi_annee`"],
     ["Q3", "usagers et tués par mode de déplacement", "`v_usagers_mode`"],
     ["Q3", "usagers par rôle (conducteur, passager, piéton)", "`v_usagers_role`"],
     ["Q4", "tués et accidents pour 100 000 habitants", "`v_taux_100k`"],
     ["Q4", "accidents par département", "`v_accidents_departement`"],
     ["Q5", "part des accidents de nuit", "`v_part_nuit`"],
     ["Q5", "accidents par heure et par jour", "`v_heatmap_heure_jour`"],
     ["Q2", "gravité croisée avec l'âge des victimes", "`v_gravite_age`"]],
    [1.8, 10.2, 5.0],
)

table(
    ["Année", "Accidents", "Tués", "Blessés graves", "Blessés légers", "Taux de gravité"],
    [["2019", "58 840", "3 498", "20 858", "53 307", "5,94 %"],
     ["2020", "47 744", "2 780", "16 775", "42 473", "5,82 %"],
     ["2021", "56 518", "3 219", "19 093", "51 733", "5,70 %"],
     ["2022", "55 302", "3 550", "19 260", "49 981", "6,42 %"],
     ["2023", "54 822", "3 398", "19 271", "49 603", "6,20 %"],
     ["Total", "273 226", "16 445", "95 257", "247 097", "6,02 %"]],
    [2.0, 3.0, 2.4, 3.2, 3.2, 3.2],
    align_right=[1, 2, 3, 4, 5],
)

para(
    "La lecture est nette : chute historique en 2020 sous l'effet des confinements (−18,8 % d'accidents), "
    "retour en 2021 à un niveau proche de 2019, puis **plateau 2022-2023**. Sur l'ensemble de la période, les "
    "accidents reculent de **6,8 %** et les tués de **2,9 %** : la baisse est réelle mais deux fois plus faible "
    "en vies humaines qu'en accidents, ce qui traduit une hausse de la létalité (5,94 % en 2019 contre 6,20 % en 2023)."
)

figure("01_annuel.png", 11.6, "Évolution annuelle des accidents et des personnes tuées, 2019-2023")

para(
    "La ventilation par mode de déplacement est l'indicateur le plus discriminant. Le véhicule léger concentre "
    "l'essentiel du volume (362 058 usagers, 7 916 tués), mais c'est le **piéton** qui présente la létalité la plus "
    "élevée par usager impliqué (5,1 %), devant le deux-roues motorisé (3,7 %) et le vélo (3,8 %). Autrement dit, "
    "le risque n'est pas seulement une question de volume : à exposition égale, un piéton a près de deux fois plus "
    "de chances de mourir qu'un automobiliste."
)

figure("02_modes.png", 9.4, "Personnes tuées par mode de déplacement, 2019-2023")

para(
    "La question Q4 ne peut pas être traitée par un simple classement en volume : elle exige de rapporter les "
    "victimes à la population exposée. C'est l'objet du **drill-across** entre `fait_accidents` et `fait_population`, "
    "qui produit un taux de tués pour 100 000 habitants par département et par an. En 2023, les valeurs les plus "
    "élevées concernent des départements ruraux peu peuplés (Lozère 14,4 ; Cher 13,7 ; Jura 12,0), tandis que les "
    "départements urbains les plus accidentogènes en volume affichent des taux nettement plus faibles : le volume "
    "et le risque relatif ne se confondent pas."
)

figure("03_taux_2023.png", 11.2, "Taux de tués pour 100 000 habitants par département, 2023")

# ================================================================ 6. ETL
doc.add_heading("6. Chaîne ETL", level=1)

para(
    "L'ETL est découpé en deux scripts : `01_download.py` récupère les sources, `02_etl.py` construit l'entrepôt. "
    "Le chargement est un **rafraîchissement complet** (TRUNCATE puis COPY) : le processus est donc rejouable à "
    "l'identique, ce qui est la condition d'un résultat reproductible et vérifiable."
)

table(
    ["Étape", "Traitement réalisé"],
    [["1. Extraction", "lecture des 18 CSV et des 3 référentiels JSON, typage, contrôle d'encodage"],
     ["2. Nettoyage", "suppression des doublons, gestion des manquants, normalisation des formats et des codes INSEE"],
     ["3. Dimensions", "chargement de `dim_temps`, `dim_heure`, `dim_geo` (SCD2), `dim_conditions`, `dim_mode`, "
                       "`dim_usager_cat`, `dim_gravite` — **avant** les faits"],
     ["4. Faits", "construction des clés de substitution puis chargement des trois tables de faits par `COPY`"],
     ["5. Contrôles", "réconciliation avec les sources, journalisation des rejets et de l'exécution"]],
    [3.0, 14.4],
)

para(
    "Sur le dernier chargement : **1 649 630 lignes lues**, **893 197 lignes chargées** dans les tables de faits, "
    "**55 lignes rejetées** (doublons de véhicules) et une durée totale de **2 min 40 s**. Chaque exécution laisse "
    "une trace dans `etl_run` (début, fin, statut, années traitées, volumes, nombre de rejets) et chaque ligne "
    "écartée est décrite dans `rejet` (étape, source, clé, motif, valeur d'origine). Le contrôle de réconciliation "
    "sur les personnes tuées conclut à un **écart nul** : 16 445 tués dans les fichiers sources, 16 445 dans l'entrepôt."
)

table(
    ["Étape", "Source", "Motif du rejet", "Lignes"],
    [["Chargement des véhicules", "vehicules 2019", "doublon sur la clé (Num_Acc, num_veh)", "53"],
     ["Chargement des véhicules", "vehicules 2022", "doublon sur la clé (Num_Acc, num_veh)", "2"],
     ["**Total**", "", "", "**55**"]],
    [4.6, 3.4, 7.4, 2.0],
    align_right=[3],
)

para(
    "La rejouabilité a été vérifiée en exécutant le chargement complet plusieurs fois de suite : les volumes "
    "obtenus sont identiques et l'écart de réconciliation reste nul, ce qui confirme qu'aucun état résiduel ne "
    "subsiste d'une exécution à l'autre."
)

# ================================================================ 7. DIFFICULTES
doc.add_heading("7. Difficultés techniques et réponses apportées", level=1)

table(
    ["Difficulté rencontrée", "Réponse apportée"],
    [["Changement de format des BAAC en 2019 : `catu` ne code plus que le rôle, la catégorie de véhicule "
      "passe dans le fichier véhicules",
      "lecture du rôle dans `usagers`, jointure `usagers × vehicules` sur (Num_Acc, num_veh) pour reconstituer "
      "le mode, et construction de `dim_mode` (41 modalités)"],
     ["Aucun droit administrateur sur le poste",
      "PostgreSQL et Grafana en versions portables, initialisation locale de la base, ports non standard "
      "(5434 et 3000), aucun service Windows installé"],
     ["Grafana n'embarque pas de couche sémantique",
      "les définitions métier sont isolées dans 10 vues SQL : le tableau de bord ne contient aucun calcul"],
     ["Réconciliation des tués entre deux fichiers de granularités différentes",
      "agrégation des usagers vers l'accident avant comparaison, puis contrôle automatique de l'écart"],
     ["Panneaux multi-séries agrégés en une valeur unique (option `reduceOptions` implicite)",
      "détection lors de la revue visuelle, correction des panneaux concernés et ajout d'une recette automatisée "
      "qui rejoue les 10 requêtes via l'API Grafana"],
     ["Base de données sans service Windows ni compte administrateur",
      "initialisation locale (`initdb`, authentification locale), démarrage et arrêt par scripts, journalisation "
      "dans un fichier de log du projet"],
     ["Aucun moteur de rendu d'images dans Grafana (plugin non disponible hors ligne)",
      "captures du tableau de bord réalisées par navigateur en mode headless, avec budget de temps virtuel "
      "pour laisser les panneaux se charger"]],
    [8.2, 9.2],
)

# ================================================================ 8. DASHBOARD
doc.add_heading("8. Tableau de bord", level=1)

para(
    "Le tableau de bord Grafana comporte **11 panneaux** et deux filtres globaux multi-valeurs (année et mode de "
    "déplacement), propagés à l'ensemble des visuels. Chaque panneau répond à une question identifiée : quatre "
    "cartes de synthèse (Q1, Q2), une série temporelle mensuelle (Q1), une jauge de nuit (Q5), deux classements "
    "de départements (Q4), une répartition par mode (Q3), un tableau de taux pour 100 000 habitants croisant "
    "accidents et population (Q4), un histogramme horaire (Q5) et un panneau de documentation intégré."
)

table(
    ["Panneau", "Type", "Question"],
    [["Accidents corporels, personnes tuées, blessés graves", "cartes de synthèse", "Q1"],
     ["Taux de gravité", "carte de synthèse", "Q2"],
     ["Évolution mensuelle des accidents et des tués", "série temporelle", "Q1"],
     ["Part des accidents de nuit", "jauge", "Q5"],
     ["Top 15 des départements (accidents)", "barres horizontales", "Q4"],
     ["Usagers impliqués par mode de déplacement", "anneau + légende", "Q3"],
     ["Taux de tués pour 100 000 habitants", "tableau avec barres", "Q4"],
     ["Accidents selon l'heure de la journée", "histogramme", "Q5"],
     ["À propos de ce tableau de bord", "texte", "documentation"]],
    [8.6, 4.6, 3.8],
)

figure("10_dashboard.png", 16.0, "Tableau de bord Grafana — vue complète, 2019-2023")

para(
    "Trois partis pris ont guidé la conception : la **clarté avant le volume** (onze panneaux, pas trente), "
    "la **cohérence des chiffres** (toutes les requêtes passent par les mêmes vues) et l'**absence de friction** "
    "pour la démonstration : l'accès en lecture est anonyme (rôle Viewer), tandis que l'administration reste "
    "protégée. Le tableau de bord et la source de données sont provisionnés par fichiers YAML : aucune "
    "configuration manuelle n'est nécessaire au démarrage."
)

# ================================================================ 8. VALIDATION
doc.add_heading("9. Validation", level=1)

para(
    "La validation combine une réconciliation automatique avec les fichiers sources et une recette de bout en bout "
    "du tableau de bord, exécutée à chaque modification."
)

table(
    ["Contrôle", "Attendu", "Obtenu", "Écart"],
    [["Accidents chargés", "273 226", "273 226", "0"],
     ["Usagers chargés", "619 971", "619 971", "0"],
     ["Personnes tuées", "16 445", "16 445", "0"],
     ["Lignes rejetées", "55", "55", "0"],
     ["Recette SQL (10 requêtes de contrôle)", "10 / 10", "10 / 10", "—"],
     ["Recette API Grafana (10 panneaux)", "10 / 10", "10 / 10", "—"]],
    [7.4, 3.4, 3.4, 3.2],
    align_right=[1, 2, 3],
)

# ================================================================ 9. LIMITES
doc.add_heading("10. Limites et perspectives", level=1)

bullet("**Population constante sur la période.** Le référentiel ne fournit qu'un millésime : le taux pour "
       "100 000 habitants est donc une approximation, et il reste sensible aux départements faiblement peuplés.")
bullet("**SCD type 2 en place mais sans changement de version.** Un seul millésime de référentiel est chargé ; "
       "un second millésime permettrait de démontrer réellement l'historisation.")
bullet("**3 731 accidents sans commune identifiée** (2 782 codes vides) sont conservés dans le périmètre national "
       "mais exclus des analyses géographiques.")
bullet("**Pas de rendu cartographique** : le plugin de rendu d'images et les tuiles cartographiques ne sont pas "
       "disponibles hors ligne, la dimension géographique est donc exploitée par classements.")
bullet("**Perspectives** : filtre géographique en cascade (région → département), comparaison chiffrée N / N-1, "
       "fait complémentaire sur les véhicules, et chargement incrémental par année.")

# ================================================================ 10. CONCLUSION
doc.add_heading("11. Conclusion", level=1)

para(
    "Le projet livre une chaîne décisionnelle complète et rejouable : des sources ouvertes à un tableau de bord "
    "opérationnel, en passant par un entrepôt modélisé, documenté et contrôlé. Les cinq questions initiales "
    "trouvent une réponse chiffrée et vérifiable, et les limites sont identifiées plutôt que masquées. "
    "L'ensemble tient dans un dossier autonome, démarrable par un simple script et sans droits administrateur."
)

table(
    ["Membre", "Contribution principale"],
    [["Ala Jamli", "sources, modèle dimensionnel, ETL, indicateurs"],
     ["Mohamed Dhia Khammar", "tableau de bord, validation, documentation"],
     ["Travail commun", "choix d'architecture, rapport et soutenance"]],
    [5.4, 12.0],
)

# ================================================================ ANNEXES
doc.add_heading("Annexe A — Reproduire la chaîne", level=1)

para(
    "Le projet est autonome : il ne dépend d'aucune installation préalable et se relance après un redémarrage "
    "de la machine sans perte de données (les fichiers de la base sont conservés dans `tools/pgdata`)."
)

table(
    ["Élément", "Version / format", "Emplacement"],
    [["PostgreSQL", "16.4, binaires portables", "`tools\\pgsql`"],
     ["Grafana", "11.3.0, version portable", "`grafana\\`"],
     ["Python", "3.13 (pandas, psycopg 3, matplotlib, python-pptx)", "poste de travail, `pip --user`"],
     ["Données sources", "18 CSV (195 Mo) + 3 référentiels JSON", "`sources\\`"],
     ["Base", "`dw_accidents`, port 5434", "`tools\\pgdata`"]],
    [3.4, 8.0, 5.6],
)

bullet("**Démarrer** : double-clic sur `demarrer.bat` — PostgreSQL puis Grafana, et ouverture du tableau de bord.")
bullet("**Recharger l'entrepôt de zéro** : `recharger_donnees.bat` — téléchargement, ETL complet et vues (≈ 2 min 40 s).")
bullet("**Contrôler** : `python etl\\99_verif_dashboard.py` (SQL) et `python etl\\98_verif_grafana.py` (API Grafana).")
bullet("**Arrêter** : `arreter.bat`.")

doc.add_heading("Annexe B — Calcul du taux pour 100 000 habitants", level=1)

para(
    "Le taux illustre le principe du drill-across : deux tables de faits, unies par des dimensions conformes. "
    "Les victimes sont agrégées par département et par année, la population est sommée sur le même périmètre, "
    "puis le rapport est calculé après normalisation par le nombre d'années sélectionnées."
)

code = """SELECT nom_departement,
       SUM(nb_accidents) AS accidents,
       SUM(nb_tues)      AS tues,
       ROUND(SUM(nb_tues)::numeric
             / NULLIF(MAX(population) * COUNT(DISTINCT annee), 0)
             * 100000, 1) AS taux_pour_100k
FROM v_taux_100k
WHERE annee BETWEEN 2019 AND 2023
GROUP BY nom_departement
ORDER BY taux_pour_100k DESC;"""

box = doc.add_table(rows=1, cols=1)
box.autofit = False
cell = box.rows[0].cells[0]
cell.width = Cm(17.0)
shade(cell, "F3F4F6")
cell.text = ""
first = True
for line in code.split("\n"):
    p = cell.paragraphs[0] if first else cell.add_paragraph()
    first = False
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    r = p.add_run(line if line else " ")
    r.font.name = "Consolas"
    r.font.size = Pt(8)

doc.save(OUT)
print("DOCX :", OUT)
print("Figures :", _pic[0])
