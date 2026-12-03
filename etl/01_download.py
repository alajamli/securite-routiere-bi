"""
ETAPE 1 - COLLECTE DES DONNEES SOURCES
=====================================
Telecharge les fichiers BAAC (accidents corporels) depuis data.gouv.fr
et les referentiels geographiques depuis geo.api.gouv.fr.

Usage :
    python etl/01_download.py                 -> annees par defaut (2019-2023)
    python etl/01_download.py --annees 2019 2020 2021 2022 2023 2024
    python etl/01_download.py --all           -> toutes les annees disponibles

Sortie :
    sources/baac/<annee>/caract.csv | lieux.csv | vehicules.csv | usagers.csv
    sources/referentiel/communes.json
    sources/referentiel/regions.json
    sources/referentiel/departements.json
    sources/referentiel/_manifest.json
"""
import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources"
BAAC_DIR = SRC / "baac"
REF_DIR = SRC / "referentiel"

DATASET_API = (
    "https://www.data.gouv.fr/api/1/datasets/"
    "bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-"
    "annees-de-2005-a-2023/"
)
GEO_API = "https://geo.api.gouv.fr"

TYPES = ("caract", "lieux", "vehicules", "usagers")
DEFAULT_YEARS = [2019, 2020, 2021, 2022, 2023]


def http_json(url: str, retries: int = 4):
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "projet-bi/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"Echec API {url}: {last}")


def http_file(url: str, dest: Path, retries: int = 4) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1024:
        return dest.stat().st_size
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "projet-bi/1.0"})
            with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            return dest.stat().st_size
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"Echec telechargement {url}: {last}")


def classify(title: str):
    """Retourne (type, annee) pour une ressource, ou None."""
    t = title.lower().strip()
    if "immatricul" in t:
        return None
    m = re.search(r"(19|20)\d{2}", t)
    if not m:
        return None
    annee = int(m.group(0))
    # la source contient les deux orthographes : caract... et carcteristiques...
    if "caract" in t or "carct" in t:
        return ("caract", annee)
    if t.startswith("lieux"):
        return ("lieux", annee)
    if t.startswith("vehicules"):
        return ("vehicules", annee)
    if t.startswith("usagers"):
        return ("usagers", annee)
    return None


def build_index():
    print("  lecture du catalogue data.gouv.fr ...")
    meta = http_json(DATASET_API)
    print(f"  dataset : {meta.get('title')}")
    print(f"  ressources : {len(meta.get('resources', []))}")
    # les ressources arrivent de la plus recente a la plus ancienne :
    # on garde la premiere occurrence pour chaque (annee, type)
    index = {}
    for res in meta.get("resources", []):
        if (res.get("format") or "").lower() != "csv":
            continue
        c = classify(res.get("title", ""))
        if not c:
            continue
        key = c
        if key not in index:
            index[key] = res
    return meta, index


def download_baac(years):
    meta, index = build_index()
    available = sorted({y for (_, y) in index})
    print(f"  annees disponibles : {min(available)} -> {max(available)}")
    manifest = []
    for y in years:
        print(f"\n[{y}]")
        for typ in TYPES:
            res = index.get((typ, y))
            if not res:
                print(f"  !! {typ}-{y} introuvable -> ignore")
                continue
            dest = BAAC_DIR / str(y) / f"{typ}.csv"
            size = http_file(res["url"], dest)
            print(f"  {dest.name:<14} {size/1024:8.1f} Ko")
            manifest.append(
                {
                    "annee": y,
                    "type": typ,
                    "fichier": str(dest.relative_to(ROOT)),
                    "octets": size,
                    "source_url": res["url"],
                    "source_titre": res.get("title"),
                    "licence": "Licence Ouverte 2.0 (Etalab)",
                }
            )
    return manifest


def download_referentiel():
    print("\n[referentiel geographique]")
    REF_DIR.mkdir(parents=True, exist_ok=True)
    specs = {
        "communes.json": f"{GEO_API}/communes?fields=nom,code,codeDepartement,codeRegion,population&format=json",
        "departements.json": f"{GEO_API}/departements?fields=nom,code,codeRegion&format=json",
        "regions.json": f"{GEO_API}/regions?fields=nom,code&format=json",
    }
    out = []
    for name, url in specs.items():
        data = http_json(url)
        dest = REF_DIR / name
        dest.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  {name:<22} {len(data):6d} enregistrements")
        out.append({"fichier": str(dest.relative_to(ROOT)), "n": len(data), "source_url": url})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--annees", nargs="*", type=int, default=DEFAULT_YEARS)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    if args.all:
        _, index = build_index()
        years = sorted({y for (_, y) in index})
    else:
        years = sorted(set(args.annees))

    print("=" * 60)
    print("ETAPE 1 - COLLECTE DES SOURCES")
    print("=" * 60)
    print(f"Annees demandees : {years}")

    man_baac = download_baac(years)
    man_ref = download_referentiel()

    manifest = {
        "genere_le": time.strftime("%Y-%m-%d %H:%M:%S"),
        "annees": years,
        "sources_baac": man_baac,
        "sources_referentiel": man_ref,
        "licence": "Licence Ouverte 2.0 (Etalab) - data.gouv.fr / geo.api.gouv.fr",
    }
    (SRC / "_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    total = sum(m["octets"] for m in man_baac)
    print("\n" + "-" * 60)
    print(f"OK - {len(man_baac)} fichiers BAAC, {total/1024/1024:.1f} Mo")
    print(f"Manifeste : sources/_manifest.json")
    print(f"Duree : {time.time()-t0:.1f}s")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        print(f"\nERREUR : {e}", file=sys.stderr)
        sys.exit(1)
