"""Verifie que toutes les requetes des panneaux Grafana s'executent sans erreur."""
import json
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "grafana" / "dashboards" / "p2-accidents.json"

VARS = {
    "${annee:sqlstring}": "'2019','2020','2021','2022','2023'",
    "${mode:sqlstring}": "'Autre véhicule','Deux-roues motorisé','EDP motorisé','Engin spécial','Non déterminé','Piéton','Poids lourd','Tracteur agricole','Transport en commun','Utilitaire','Véhicule léger','Vélo'",
}

dash = json.loads(DASH.read_text(encoding="utf-8"))
conn = psycopg.connect(host="127.0.0.1", port=5434, dbname="dw_accidents", user="postgres")

ok = err = 0
for p in dash["panels"]:
    for t in p.get("targets", []):
        sql = t["rawSql"]
        for k, v in VARS.items():
            sql = sql.replace(k, v)
        try:
            cur = conn.execute(sql)
            rows = cur.fetchall()
            first = rows[0] if rows else ()
            print(f"OK   {p['title'][:48]:48} | {len(rows):>3} lignes | {first}")
            ok += 1
        except Exception as e:  # noqa: BLE001
            print(f"ERR  {p['title'][:48]:48} | {e}")
            err += 1

print(f"\n{ok} requete(s) OK, {err} erreur(s)")
conn.close()
