"""
ETAPE 2 - ETL : nettoyage, transformation, chargement
=====================================================
Construit l'entrepot en constellation a partir des CSV BAAC + referentiel geo.

Principes :
  - traitement REJOUABLE : re-executer le script recharge tout a l'identique
  - chargement des DIMENSIONS avant les FAITS
  - lignes invalides -> table `rejet` avec motif
  - chaque execution -> une ligne dans `etl_run`

Usage :
    python etl/02_etl.py                       # toutes les annees presentes dans sources/baac
    python etl/02_etl.py --annees 2019 2020
    python etl/02_etl.py --reinit              # recree le schema avant chargement
"""
import argparse
import hashlib
import io
import json
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import psycopg

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources"
SQL = ROOT / "sql"
DOCS = ROOT / "docs"

DB = dict(host="127.0.0.1", port=5434, dbname="dw_accidents", user="postgres")

MOIS = ["", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet",
        "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]

LIB_LUM = {1: "Plein jour", 2: "Crépuscule ou aube", 3: "Nuit sans éclairage public",
           4: "Nuit avec éclairage non allumé", 5: "Nuit avec éclairage allumé"}
LIB_ATM = {1: "Normale", 2: "Pluie légère", 3: "Pluie forte", 4: "Neige ou verglas",
           5: "Brouillard ou fumée", 6: "Vent fort ou tempête", 7: "Temps éblouissant",
           8: "Temps couvert", 9: "Autre"}
LIB_AGG = {1: "Hors agglomération", 2: "En agglomération"}
LIB_INT = {1: "Hors intersection", 2: "Intersection en X", 3: "Intersection en Y",
           4: "Intersection en T", 5: "Intersection en +", 6: "Giratoire",
           7: "Place", 8: "Passage à niveau", 9: "Autre"}
LIB_CATR = {1: "Autoroute", 2: "Route nationale", 3: "Route départementale",
            4: "Voie communale", 5: "Hors réseau public", 6: "Parking",
            7: "Route métropole urbaine", 9: "Autre"}

# Depuis 2019, `catu` ne code plus que le ROLE de l'usager.
# (source : description officielle des bases BAAC, data.gouv.fr)
CAT_USAGER = {
    1: "Conducteur",
    2: "Passager",
    3: "Piéton",
    9: "Non renseigné",
}

# La catégorie de véhicule est portée par `catv` dans le fichier vehicules.
# Hiérarchie : catv (détail) -> mode de déplacement (niveau d'analyse)
CATV_LIB = {
    0: "Indéterminable",
    1: "Bicyclette",
    2: "Cyclomoteur < 50 cm3",
    3: "Voiturette / quadricycle carrossé",
    4: "Scooter immatriculé (réf. obsolète)",
    5: "Motocyclette (réf. obsolète)",
    6: "Side-car (réf. obsolète)",
    7: "Voiture particulière (VL seul)",
    8: "VL + caravane (réf. obsolète)",
    9: "VL + remorque (réf. obsolète)",
    10: "Véhicule utilitaire (1,5-3,5 t)",
    11: "VU + caravane (réf. obsolète)",
    12: "VU + remorque (réf. obsolète)",
    13: "Poids lourd 3,5-7,5 t",
    14: "Poids lourd > 7,5 t",
    15: "Poids lourd > 3,5 t + remorque",
    16: "Tracteur routier seul",
    17: "Tracteur routier + semi-remorque",
    18: "Transport en commun (ref. obsolete)",
    19: "Tramway (réf. obsolète)",
    20: "Engin spécial",
    21: "Tracteur agricole",
    30: "Scooter < 50 cm3",
    31: "Motocyclette 50-125 cm3",
    32: "Scooter 50-125 cm3",
    33: "Motocyclette > 125 cm3",
    34: "Scooter > 125 cm3",
    35: "Quad léger <= 50 cm3",
    36: "Quad lourd > 50 cm3",
    37: "Autobus",
    38: "Autocar",
    39: "Train",
    40: "Tramway",
    41: "3RM <= 50 cm3",
    42: "3RM 50-125 cm3",
    43: "3RM > 125 cm3",
    50: "EDP à moteur",
    60: "EDP sans moteur",
    80: "VAE (vélo à assistance électrique)",
    99: "Autre véhicule",
}

MODE_BY_CATV = {
    0: "Non déterminé", 1: "Vélo", 2: "Deux-roues motorisé",
    3: "Véhicule léger", 4: "Deux-roues motorisé", 5: "Deux-roues motorisé",
    6: "Deux-roues motorisé", 7: "Véhicule léger", 8: "Véhicule léger",
    9: "Véhicule léger", 10: "Utilitaire", 11: "Utilitaire", 12: "Utilitaire",
    13: "Poids lourd", 14: "Poids lourd", 15: "Poids lourd",
    16: "Poids lourd", 17: "Poids lourd",
    18: "Transport en commun", 19: "Transport en commun", 20: "Engin spécial",
    21: "Tracteur agricole", 30: "Deux-roues motorisé", 31: "Deux-roues motorisé",
    32: "Deux-roues motorisé", 33: "Deux-roues motorisé", 34: "Deux-roues motorisé",
    35: "Autre véhicule", 36: "Autre véhicule",
    37: "Transport en commun", 38: "Transport en commun", 39: "Transport en commun",
    40: "Transport en commun", 41: "Deux-roues motorisé", 42: "Deux-roues motorisé",
    43: "Deux-roues motorisé", 50: "EDP motorisé", 60: "Vélo", 80: "Vélo",
    99: "Autre véhicule",
}

# Ligne technique : un piéton n'occupe pas un véhicule, même si le fichier
# BAAC le rattache à un `num_veh` (véhicule stationné heurté, par exemple).
ID_MODE_PIETON = -1

GRAVITE = {1: "Indemné", 2: "Tué", 3: "Blessé hospitalisé", 4: "Blessé léger"}


# ---------------------------------------------------------------------
# utilitaires
# ---------------------------------------------------------------------
def log(msg=""):
    print(msg, flush=True)


def read_csv(path: Path) -> pd.DataFrame:
    """Lit un CSV BAAC en detectant l'encodage (utf-8 sinon latin-1)."""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("latin-1", errors="replace")
    df = pd.read_csv(io.StringIO(text), sep=";", dtype=str, keep_default_na=False,
                     na_values=[""], low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    # derive de schema constatee sur la source : 2022 utilise "Accident_Id"
    ren = {c: "Num_Acc" for c in df.columns if c.lower() in ("accident_id", "num_acc") and c != "Num_Acc"}
    if ren:
        df = df.rename(columns=ren)
    for c in df.columns:
        df[c] = df[c].astype("string").str.strip()
    return df


def num(s):
    """Convertit une colonne texte en numerique, -1/None/vide -> NA."""
    v = pd.to_numeric(s, errors="coerce")
    return v.mask(v < 0)


def copy_df(cur, table: str, df: pd.DataFrame, cols):
    if df.empty:
        return 0
    buf = io.StringIO()
    df[cols].to_csv(buf, index=False, header=False, na_rep="", quoting=0)
    buf.seek(0)
    with cur.copy(f"COPY {table} ({','.join(cols)}) FROM STDIN WITH (FORMAT csv)") as cp:
        cp.write(buf.getvalue())
    return len(df)


def empreinte(*vals) -> str:
    return hashlib.md5("|".join("" if v is None else str(v) for v in vals).encode()).hexdigest()[:32]


def normaliser_commune(code):
    """Regle de gestion : les arrondissements municipaux (Paris, Lyon, Marseille)
    sont rattaches a leur commune parente, car le referentiel INSEE ne contient
    que la commune. Les codes non numeriques sont consideres comme inconnus."""
    if code is None or (isinstance(code, float) and pd.isna(code)):
        return None
    c = str(code).strip().zfill(5)
    if not c.isdigit():
        return None
    n = int(c)
    if 75101 <= n <= 75120:      # Paris
        return "75056"
    if 69381 <= n <= 69389:      # Lyon
        return "69123"
    if 13201 <= n <= 13216:      # Marseille
        return "13055"
    return c


# ---------------------------------------------------------------------
# dimensions de reference
# ---------------------------------------------------------------------
def load_temps(cur, dmin: date, dmax: date):
    dates = pd.date_range(dmin, dmax, freq="D")
    df = pd.DataFrame({
        "id_temps": dates.strftime("%Y%m%d").astype(int),
        "date_complete": dates.strftime("%Y-%m-%d"),
        "jour": dates.day,
        "mois": dates.month,
        "lib_mois": [MOIS[m] for m in dates.month],
        "trimestre": dates.quarter,
        "annee": dates.year,
        "num_semaine": dates.isocalendar().week.astype(int),
        "lib_jour_semaine": [JOURS[d] for d in dates.dayofweek],
        "est_weekend": dates.dayofweek >= 5,
    })
    cur.execute("TRUNCATE dim_temps CASCADE")
    return copy_df(cur, "dim_temps", df, list(df.columns))


def load_heure(cur):
    rows = []
    for h in range(24):
        if h < 6:
            t = "Nuit"
        elif h < 12:
            t = "Matin"
        elif h < 18:
            t = "Après-midi"
        elif h < 22:
            t = "Soir"
        else:
            t = "Nuit"
        rows.append((h, h, f"{h:02d}:00", t))
    df = pd.DataFrame(rows, columns=["id_heure", "heure", "lib_heure", "tranche"])
    cur.execute("TRUNCATE dim_heure CASCADE")
    return copy_df(cur, "dim_heure", df, list(df.columns))


def load_categories(cur):
    """Dimensions de reference : role de l'usager, gravite, mode de deplacement."""
    df = pd.DataFrame(
        [(k, k, v) for k, v in CAT_USAGER.items()],
        columns=["id_cat", "code_catu", "libelle"])
    cur.execute("TRUNCATE dim_usager_cat CASCADE")
    n1 = copy_df(cur, "dim_usager_cat", df, list(df.columns))

    # mode de deplacement : ligne technique pieton + un enregistrement par code catv
    modes = [(ID_MODE_PIETON, "Piéton (hors véhicule)", "Piéton")]
    modes += [(k, lib, MODE_BY_CATV[k]) for k, lib in sorted(CATV_LIB.items())]
    dm = pd.DataFrame(modes, columns=["id_mode", "libelle_catv", "mode"])
    cur.execute("TRUNCATE dim_mode CASCADE")
    n15 = copy_df(cur, "dim_mode", dm, list(dm.columns))

    dg = pd.DataFrame([(k, k, v) for k, v in GRAVITE.items()],
                      columns=["id_gravite", "code", "libelle"])
    cur.execute("TRUNCATE dim_gravite CASCADE")
    n2 = copy_df(cur, "dim_gravite", dg, list(dg.columns))
    return n1, n15, n2


def load_geo(cur, dmin: date):
    """Charge dim_geo avec une vraie logique SCD Type 2."""
    communes = json.loads((SRC / "referentiel" / "communes.json").read_text(encoding="utf-8"))
    deps = {d["code"]: d["nom"] for d in json.loads((SRC / "referentiel" / "departements.json").read_text(encoding="utf-8"))}
    regs = {r["code"]: r["nom"] for r in json.loads((SRC / "referentiel" / "regions.json").read_text(encoding="utf-8"))}

    cur.execute("SELECT code_commune, version, empreinte, est_courant FROM dim_geo")
    existant = {(r[0], r[1]): (r[2], r[3]) for r in cur.fetchall()}

    nouvelles, fermees, maj = [], [], 0
    for c in communes:
        code = str(c.get("code", "")).zfill(5)
        nom = c.get("nom") or "?"
        dep = str(c.get("codeDepartement") or "")
        reg = str(c.get("codeRegion") or "")
        pop = c.get("population") or 0
        emp = empreinte(nom, dep, reg, pop)
        nd = (code, nom, dep, deps.get(dep, f"Collectivité {dep}"), reg, regs.get(reg, f"Région {reg}"),
              int(pop), int(dep in deps), dmin.isoformat(), None, True, emp)

        v1 = existant.get((code, 1))
        if v1 is None:
            nouvelles.append((1,) + nd)
        elif v1[0] != emp and v1[1]:
            fermees.append((code, 1))
            nouvelles.append((2,) + nd)
            maj += 1

    # ligne technique pour les communes non referencees
    if ("00000", 1) not in existant:
        nouvelles.append((1, "00000", "Commune inconnue", "00", "Département inconnu",
                          "00", "Région inconnue", 0, 0, dmin.isoformat(), None, True,
                          empreinte("inconnu")))

    for code, ver in fermees:
        cur.execute("UPDATE dim_geo SET est_courant=FALSE, date_fin=%s WHERE code_commune=%s AND version=%s",
                    (dmin, code, ver))
    if nouvelles:
        df = pd.DataFrame(nouvelles, columns=["version", "code_commune", "nom_commune", "code_departement",
                                              "nom_departement", "code_region", "nom_region", "population",
                                              "est_perimetre", "date_debut", "date_fin", "est_courant",
                                              "empreinte"])
        copy_df(cur, "dim_geo", df, list(df.columns))
    return len(nouvelles), maj


def load_conditions(cur, df_cond: pd.DataFrame):
    cur.execute("TRUNCATE dim_conditions CASCADE")
    df = df_cond.drop_duplicates().reset_index(drop=True)
    df.insert(0, "id_conditions", range(1, len(df) + 1))
    return copy_df(cur, "dim_conditions", df, list(df.columns))


def load_population(cur, annees):
    """Fait d'etat annuel : population par commune et par annee."""
    cur.execute("""
        INSERT INTO fait_population (id_geo, annee, population)
        SELECT id_geo, a.annee, COALESCE(population,0)
        FROM dim_geo, unnest(%s::smallint[]) AS a(annee)
        WHERE est_courant AND population IS NOT NULL
        ON CONFLICT (id_geo, annee) DO UPDATE SET population = EXCLUDED.population
    """, (annees,))
    cur.execute("SELECT count(*) FROM fait_population")
    return cur.fetchone()[0]


# ---------------------------------------------------------------------
# main
# ---------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--annees", nargs="*", type=int)
    ap.add_argument("--reinit", action="store_true")
    args = ap.parse_args()

    dispo = sorted(int(p.name) for p in (SRC / "baac").iterdir() if p.is_dir() and p.name.isdigit())
    annees = sorted(set(args.annees)) if args.annees else dispo
    if not annees:
        log("Aucune source trouvee. Lancez d'abord etl/01_download.py")
        return 1

    t0 = time.time()
    conn = psycopg.connect(**DB, autocommit=False)
    cur = conn.cursor()

    if args.reinit:
        log("Reinitialisation du schema ...")
        cur.execute((SQL / "01_schema.sql").read_text(encoding="utf-8"))
        conn.commit()

    cur.execute("INSERT INTO etl_run (annees, statut) VALUES (%s,'EN_COURS') RETURNING id_run",
                (",".join(map(str, annees)),))
    id_run = cur.fetchone()[0]
    conn.commit()

    stats = {"lus": 0, "charges": 0, "rejets": 0}
    rejets = []

    def rejeter(etape, source, cle, motif, valeur=""):
        rejets.append((id_run, etape, source, str(cle)[:80], motif[:200], str(valeur)[:500]))

    log("=" * 62)
    log("ETAPE 2 - ETL")
    log("=" * 62)
    log(f"Annees : {annees}")

    # ---------- 1. lecture des sources ----------
    log("\n[1/6] Lecture des sources")
    frames = {}
    for y in annees:
        d = {}
        for t in ("caract", "lieux", "vehicules", "usagers"):
            p = SRC / "baac" / str(y) / f"{t}.csv"
            if not p.exists():
                log(f"  !! {p} absent -> annee {y} ignoree")
                d = None
                break
            d[t] = read_csv(p)
            stats["lus"] += len(d[t])
            log(f"  {y}/{t:<10} {len(d[t]):>8,} lignes".replace(",", " "))
        if d:
            frames[y] = d

    if not frames:
        log("Aucune donnee exploitable.")
        return 1

    # ---------- 2. dimensions de reference ----------
    log("\n[2/6] Chargement des dimensions de reference")
    dates = []
    for y, d in frames.items():
        c = d["caract"]
        dt = pd.to_datetime(
            dict(year=num(c["an"]), month=num(c["mois"]), day=num(c["jour"])),
            errors="coerce")
        dates.append(dt.dropna())
    all_dates = pd.concat(dates)
    dmin, dmax = all_dates.min().date(), all_dates.max().date()
    log(f"  periode couverte : {dmin} -> {dmax}")

    n_temps = load_temps(cur, dmin, dmax)
    n_heure = load_heure(cur)
    n_cat, n_mode, n_grav = load_categories(cur)
    n_geo, n_scd = load_geo(cur, dmin)
    log(f"  dim_temps       {n_temps:>7,} lignes".replace(",", " "))
    log(f"  dim_heure       {n_heure:>7,} lignes".replace(",", " "))
    log(f"  dim_usager_cat  {n_cat:>7,} lignes (roles)")
    log(f"  dim_mode        {n_mode:>7,} lignes (catv -> mode)")
    log(f"  dim_gravite     {n_grav:>7,} lignes")
    log(f"  dim_geo         {n_geo:>7,} lignes (SCD2 : {n_scd} nouvelle(s) version(s))".replace(",", " "))

    # ---------- 3. transformation ----------
    log("\n[3/6] Transformation")
    fa_parts, fu_parts, cond_parts = [], [], []

    for y, d in frames.items():
        c, l, v, u = d["caract"], d["lieux"], d["vehicules"], d["usagers"]

        # --- accidents : nettoyage
        c = c.copy()
        c["id_accident"] = pd.to_numeric(c["Num_Acc"], errors="coerce")
        c["date_acc"] = pd.to_datetime(
            dict(year=num(c["an"]), month=num(c["mois"]), day=num(c["jour"])), errors="coerce")
        c["heure_acc"] = num(c["hrmn"].str.slice(0, 2))
        c["code_commune"] = c["com"].map(normaliser_commune)

        bad_date = c["date_acc"].isna()
        for _, r in c[bad_date].iterrows():
            rejeter("ACCIDENT", f"caract-{y}", r["Num_Acc"], "date invalide",
                    f"{r['an']}-{r['mois']}-{r['jour']}")
        c = c[~bad_date]

        dup = c.duplicated("id_accident", keep="first")
        for _, r in c[dup].iterrows():
            rejeter("ACCIDENT", f"caract-{y}", r["Num_Acc"], "doublon Num_Acc")
        c = c[~dup]

        # --- lieux (1 ligne par accident en general)
        l2 = l.drop_duplicates("Num_Acc").copy()
        l2["Num_Acc"] = pd.to_numeric(l2["Num_Acc"], errors="coerce")
        c = c.merge(l2[["Num_Acc", "catr"]].rename(columns={"Num_Acc": "id_accident"}),
                    on="id_accident", how="left")

        # --- vehicules : dedoublonnage sur la cle technique (Num_Acc, num_veh)
        v2 = v.copy()
        v2["Num_Acc"] = pd.to_numeric(v2["Num_Acc"], errors="coerce")
        v2["num_veh"] = v2["num_veh"].astype("string").str.strip()
        dup_v = v2.duplicated(["Num_Acc", "num_veh"], keep="first")
        for _, r in v2[dup_v].iterrows():
            rejeter("VEHICULE", f"vehicules-{y}", f"{r['Num_Acc']}/{r['num_veh']}",
                    "doublon (Num_Acc, num_veh)")
        v2 = v2[~dup_v]
        nb_veh = v2.groupby("Num_Acc").size().rename("nb_vehicules")

        u2 = u.copy()
        u2["Num_Acc"] = pd.to_numeric(u2["Num_Acc"], errors="coerce")
        u2["grav"] = num(u2["grav"])
        agg = u2.groupby("Num_Acc").agg(
            nb_usagers=("grav", "size"),
            nb_tues=("grav", lambda s: (s == 2).sum()),
            nb_blesses_graves=("grav", lambda s: (s == 3).sum()),
            nb_blesses_legers=("grav", lambda s: (s == 4).sum()),
            nb_indemnes=("grav", lambda s: (s == 1).sum()),
        )
        c = c.merge(agg, left_on="id_accident", right_index=True, how="left")
        c = c.merge(nb_veh, left_on="id_accident", right_index=True, how="left")
        for col in ("nb_usagers", "nb_tues", "nb_blesses_graves", "nb_blesses_legers",
                    "nb_indemnes", "nb_vehicules"):
            c[col] = c[col].fillna(0).astype(int)

        # --- conditions (junk)
        cc = pd.DataFrame({
            "lum": num(c["lum"]).fillna(0).astype(int),
            "atm": num(c["atm"]).fillna(0).astype(int),
            "agg": num(c["agg"]).fillna(0).astype(int),
            "int_code": num(c["int"]).fillna(0).astype(int),
            "catr": num(c["catr"]).fillna(0).astype(int),
        })
        cond_parts.append(cc)

        c["_cond_key"] = list(zip(cc["lum"], cc["atm"], cc["agg"], cc["int_code"], cc["catr"]))
        fa_parts.append(pd.DataFrame({
            "id_accident": c["id_accident"].astype("int64"),
            "id_temps": c["date_acc"].dt.strftime("%Y%m%d").astype("int64"),
            "id_heure": c["heure_acc"].fillna(0).astype(int).clip(0, 23),
            "code_commune": c["code_commune"],
            "_cond_key": c["_cond_key"],
            "nb_tues": c["nb_tues"], "nb_blesses_graves": c["nb_blesses_graves"],
            "nb_blesses_legers": c["nb_blesses_legers"], "nb_indemnes": c["nb_indemnes"],
            "nb_usagers": c["nb_usagers"], "nb_vehicules": c["nb_vehicules"],
        }))

        # --- usagers
        u2["num_veh"] = u2["num_veh"].astype("string").str.strip()
        u2["rang"] = u2.groupby("Num_Acc").cumcount()
        u2["id_usager"] = u2["Num_Acc"].astype("int64") * 1000 + u2["rang"]
        u2["an_nais"] = num(u2["an_nais"])
        u2["catu"] = num(u2["catu"]).fillna(9).astype(int)
        u2["grav"] = u2["grav"].fillna(1).astype(int)

        # integration usagers x vehicules : la categorie de vehicule (catv)
        # n'est pas dans le fichier usagers depuis 2019 -> jointure sur (Num_Acc, num_veh)
        u2 = u2.merge(v2[["Num_Acc", "num_veh", "catv"]], on=["Num_Acc", "num_veh"], how="left")
        u2["catv_num"] = num(u2["catv"]).fillna(0).astype(int)
        # un pieton n'occupe pas un vehicule -> ligne technique dediee
        u2["id_mode"] = u2["catv_num"].where(u2["catu"] != 3, ID_MODE_PIETON).astype(int)

        u2 = u2.merge(c[["id_accident", "date_acc", "heure_acc", "code_commune"]],
                      left_on="Num_Acc", right_on="id_accident", how="inner")
        an_ref = pd.to_numeric(u2["date_acc"].dt.year, errors="coerce")
        age = (an_ref - u2["an_nais"]).where(lambda s: (s >= 0) & (s <= 110))

        fu_parts.append(pd.DataFrame({
            "id_usager": u2["id_usager"].astype("int64"),
            "id_accident": u2["id_accident"].astype("int64"),
            "id_temps": u2["date_acc"].dt.strftime("%Y%m%d").astype("int64"),
            "id_heure": u2["heure_acc"].fillna(0).astype(int).clip(0, 23),
            "code_commune": u2["code_commune"],
            "id_cat": u2["catu"].where(u2["catu"].isin([1, 2, 3]), 9).astype(int),
            "id_mode": u2["id_mode"],
            "id_gravite": u2["grav"].clip(1, 4),
            "age": age.astype("Int64"),
            "an_nais": u2["an_nais"].astype("Int64"),
            "sexe": u2["sexe"].map({"1": "M", "2": "F"}),
        }))

    # --- dimension junk
    cond = pd.concat(cond_parts, ignore_index=True).drop_duplicates()
    cond["lib_lum"] = cond["lum"].map(LIB_LUM).fillna("Non renseigné")
    cond["lib_atm"] = cond["atm"].map(LIB_ATM).fillna("Non renseigné")
    cond["lib_agg"] = cond["agg"].map(LIB_AGG).fillna("Non renseigné")
    cond["lib_int"] = cond["int_code"].map(LIB_INT).fillna("Non renseigné")
    cond["lib_catr"] = cond["catr"].map(LIB_CATR).fillna("Non renseigné")
    cond = cond[["lum", "lib_lum", "atm", "lib_atm", "agg", "lib_agg",
                 "int_code", "lib_int", "catr", "lib_catr"]].reset_index(drop=True)
    n_cond = load_conditions(cur, cond)
    log(f"  dim_conditions  {n_cond:>7,} combinaisons".replace(",", " "))

    cur.execute("SELECT lum, atm, agg, int_code, catr, id_conditions FROM dim_conditions")
    cmap = {(r[0], r[1], r[2], r[3], r[4]): r[5] for r in cur.fetchall()}

    cur.execute("SELECT code_commune, id_geo FROM dim_geo WHERE est_courant")
    gmap = dict(cur.fetchall())
    id_inconnu = gmap.get("00000", 1)

    fa = pd.concat(fa_parts, ignore_index=True)
    fu = pd.concat(fu_parts, ignore_index=True)
    fa["id_geo"] = fa["code_commune"].map(gmap).fillna(id_inconnu).astype(int)
    fu["id_geo"] = fu["code_commune"].map(gmap).fillna(id_inconnu).astype(int)
    fa["id_conditions"] = fa["_cond_key"].map(cmap).astype(int)

    nb_communes_ko = int((~fa["code_commune"].isin(gmap)).sum())
    ko_detail = (fa.loc[~fa["code_commune"].isin(gmap), "code_commune"]
                   .fillna("(vide)").value_counts().head(10))
    log(f"  accidents       {len(fa):>9,}".replace(",", " "))
    log(f"  usagers         {len(fu):>9,}".replace(",", " "))
    part_pieton = 100.0 * (fu["id_mode"] == ID_MODE_PIETON).mean()
    log(f"  usagers pietons : {part_pieton:5.1f} % | modes distincts : {fu['id_mode'].nunique()}")
    log(f"  communes hors referentiel -> geo INCONNU : {nb_communes_ko:,}".replace(",", " "))
    if nb_communes_ko:
        log("  principaux codes non resolus : " + ", ".join(f"{k}({v})" for k, v in ko_detail.items()))

    # ---------- 4. chargement des faits ----------
    log("\n[4/6] Chargement des faits (dimensions deja chargees)")
    cur.execute("TRUNCATE fait_usagers, fait_accidents")
    cols_fa = ["id_accident", "id_temps", "id_heure", "id_geo", "id_conditions",
               "nb_tues", "nb_blesses_graves", "nb_blesses_legers", "nb_indemnes",
               "nb_usagers", "nb_vehicules"]
    n_fa = copy_df(cur, "fait_accidents", fa, cols_fa)
    cols_fu = ["id_usager", "id_accident", "id_temps", "id_heure", "id_geo",
               "id_cat", "id_mode", "id_gravite", "age", "an_nais", "sexe"]
    n_fu = copy_df(cur, "fait_usagers", fu, cols_fu)
    n_pop = load_population(cur, annees)
    log(f"  fait_accidents  {n_fa:>9,}".replace(",", " "))
    log(f"  fait_usagers    {n_fu:>9,}".replace(",", " "))
    log(f"  fait_population {n_pop:>9,}".replace(",", " "))

    # ---------- 5. rejets ----------
    log("\n[5/6] Journalisation des rejets")
    if rejets:
        with cur.copy("COPY rejet (id_run, etape, source, cle, motif, valeur) FROM STDIN WITH (FORMAT csv)") as cp:
            buf = io.StringIO()
            pd.DataFrame(rejets).to_csv(buf, index=False, header=False, na_rep="", quoting=0)
            cp.write(buf.getvalue())
    log(f"  {len(rejets)} ligne(s) rejetee(s)")

    # ---------- 6. controles ----------
    log("\n[6/6] Controles de coherence")
    cur.execute("SELECT count(*), sum(nb_tues), sum(nb_blesses_graves), sum(nb_blesses_legers) FROM fait_accidents")
    n1, t1, g1, l1 = cur.fetchone()
    cur.execute("SELECT count(*), count(*) FILTER (WHERE id_gravite=2) FROM fait_usagers")
    n2, t2 = cur.fetchone()
    log(f"  accidents en base : {n1:>9,} | tues : {t1:>7,} | blesses graves : {g1:>7,} | blesses legers : {l1:>8,}".replace(",", " "))
    log(f"  usagers   en base : {n2:>9,} | tues (usagers) : {t2:>7,}".replace(",", " "))

    ecart = abs(int(t1) - int(t2))
    log(f"  reconciliation tues (accidents vs usagers) : ecart = {ecart}")
    if ecart != 0:
        log("  /!\\ ECART DETECTE - a investiguer")

    cur.execute("""UPDATE etl_run SET fin=clock_timestamp(), statut='OK', nb_lignes_lues=%s,
                   nb_lignes_chargees=%s, nb_rejets=%s, message=%s WHERE id_run=%s""",
                (stats["lus"], n_fa + n_fu, len(rejets),
                 f"ecart_tues={ecart};communes_hors_referentiel={nb_communes_ko}", id_run))
    conn.commit()

    # ---------- documentation ----------
    DOCS.mkdir(exist_ok=True)
    (DOCS / "profil_qualite.md").write_text(f"""# Profil qualité des données

Généré automatiquement par `etl/02_etl.py` le {date.today()}.

## Volume

| Table | Lignes |
|---|---:|
| fait_accidents | {n_fa} |
| fait_usagers | {n_fu} |
| fait_population | {n_pop} |
| dim_geo | {n_geo} |
| dim_conditions | {n_cond} |
| dim_usager_cat | {n_cat} |
| dim_mode | {n_mode} |
| dim_gravite | {n_grav} |
| rejets | {len(rejets)} |

## Contrôles

- Période couverte : **{dmin} → {dmax}**
- Réconciliation des tués : accidents = {t1}, usagers = {t2}, écart = **{ecart}**
- Codes commune absents du référentiel : **{nb_communes_ko}** (rattachés à `Commune inconnue`)
- Lignes rejetées : **{len(rejets)}**

### Principaux codes commune non résolus

| Code | Nb accidents |
|---|---:|
{chr(10).join(f"| `{k}` | {v} |" for k, v in ko_detail.items()) if nb_communes_ko else "| - | - |"}

> Les arrondissements municipaux (Paris 751xx, Lyon 693xx, Marseille 132xx) sont
> rattachés à leur commune parente par la règle `normaliser_commune()`.
> Les codes restants correspondent à des **communes fusionnées** (communes nouvelles) :
> c'est précisément le cas d'usage qui justifie le SCD Type 2 sur `dim_geo`.

## Règles de gestion appliquées

1. Date invalide (jour/mois/année non convertible) → rejet.
2. `Num_Acc` en doublon → on conserve la première occurrence, les suivantes sont rejetées.
3. `(Num_Acc, num_veh)` en doublon dans `vehicules` → on conserve la première occurrence, les suivantes sont rejetées.
4. Code commune absent du référentiel INSEE → rattachement à la ligne technique `00000`.
5. `an_nais` manquant ou âge hors [0;110] → âge NULL (l'usager reste chargé).
6. `catu` manquant → rôle 9 « Non renseigné ». `grav` manquant → 1 « Indemne ».
7. `catv` manquant ou inconnu → mode 0 « Non déterminé ».
8. Un usager de rôle 3 (piéton) reçoit le mode technique -1 (il n'occupe pas de véhicule).
9. Population : référentiel courant appliqué à toutes les années (limite documentée).
""", encoding="utf-8")

    log(f"\nTermine en {time.time()-t0:.1f}s")
    log(f"Documentation : docs/profil_qualite.md")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
