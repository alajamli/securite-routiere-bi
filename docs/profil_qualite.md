# Profil qualité des données

Généré automatiquement par `etl/02_etl.py` le 2026-12-03.

## Volume

| Table | Lignes |
|---|---:|
| fait_accidents | 273226 |
| fait_usagers | 619971 |
| fait_population | 174850 |
| dim_geo | 0 |
| dim_conditions | 2024 |
| dim_usager_cat | 4 |
| dim_mode | 41 |
| dim_gravite | 4 |
| rejets | 55 |

## Contrôles

- Période couverte : **2019-01-01 → 2023-12-31**
- Réconciliation des tués : accidents = 16445, usagers = 16445, écart = **0**
- Codes commune absents du référentiel : **3731** (rattachés à `Commune inconnue`)
- Lignes rejetées : **55**

### Principaux codes commune non résolus

| Code | Nb accidents |
|---|---:|
| `(vide)` | 2782 |
| `93059` | 120 |
| `69152` | 85 |
| `50602` | 81 |
| `50173` | 52 |
| `50203` | 41 |
| `49069` | 30 |
| `78524` | 27 |
| `91182` | 25 |
| `74268` | 18 |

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
