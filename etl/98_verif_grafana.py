"""
Verification de bout en bout : Grafana -> source de donnees -> PostgreSQL.
Rejoue chaque requete du tableau de bord via l'API /api/ds/query (le meme
chemin que celui utilise par l'interface) et controle que des donnees
remontent.

Usage :
    python etl/98_verif_grafana.py
"""
import base64
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "grafana" / "dashboards" / "p2-accidents.json"
URL = "http://localhost:3000/api/ds/query"
AUTH = base64.b64encode(b"admin:admin").decode()

VARS = {
    "${annee:sqlstring}": "'2019','2020','2021','2022','2023'",
    "${mode:sqlstring}": ("'Autre véhicule','Deux-roues motorisé','EDP motorisé',"
                          "'Engin spécial','Non déterminé','Piéton','Poids lourd',"
                          "'Tracteur agricole','Transport en commun','Utilitaire',"
                          "'Véhicule léger','Vélo'"),
}


def post(payload: dict) -> dict:
    req = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Basic {AUTH}"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> int:
    dash = json.loads(DASH.read_text(encoding="utf-8"))
    ok = err = 0
    for p in dash["panels"]:
        for t in p.get("targets", []):
            sql = t["rawSql"]
            for k, v in VARS.items():
                sql = sql.replace(k, v)
            payload = {
                "queries": [{
                    "refId": "A",
                    "datasource": {"type": "postgres", "uid": "dw-accidents"},
                    "rawQuery": True,
                    "rawSql": sql,
                    "format": t.get("format", "table"),
                }],
                "from": "0",
                "to": "0",
            }
            try:
                res = post(payload)
                frame = res["results"]["A"]
                if "error" in frame:
                    raise RuntimeError(frame["error"])
                data = frame["frames"][0]["data"]["values"]
                n = len(data[0]) if data else 0
                apercu = data[1][0] if len(data) > 1 and n else data[0][0] if n else None
                print(f"OK   {p['title'][:46]:46} | {n:>4} lignes | {apercu}")
                ok += 1
            except Exception as e:  # noqa: BLE001
                print(f"ERR  {p['title'][:46]:46} | {e}")
                err += 1
    print(f"\nAPI Grafana : {ok} requete(s) OK, {err} erreur(s)")
    return 0 if err == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
