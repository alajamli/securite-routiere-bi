# Projet BI — Sécurité routière en France (BAAC 2019-2023)

> IITWM 2026-2027 — Thème **P2** : accidents corporels de la circulation + population
> Chaîne complète **sources → ETL → entrepôt → tableau de bord**, sans droits administrateur.

---

## 1. Le problème traité

L'Observatoire national interministériel de la sécurité routière (ONISR) publie chaque
année les bases d'accidents corporels (BAAC). Ce sont des fichiers plats, annuels,
hétérogènes et non reliés à la démographie : impossible d'y répondre directement à des
questions aussi simples que :

| # | Question métier | Indicateur |
|---|---|---|
| Q1 | L'insécurité routière baisse-t-elle vraiment depuis 2019 ? | accidents et tués par an |
| Q2 | Quelle est la létalité d'un accident ? | taux de gravité (tués / accidents) |
| Q3 | Quels modes de déplacement paient le plus lourd tribut ? | tués par mode |
| Q4 | Où se concentre le risque, une fois la population prise en compte ? | tués pour 100 000 hab. |
| Q5 | À quelles heures et dans quelles conditions roule-t-on le plus dangereusement ? | part de nuit, accidents par heure |

Le projet construit l'entrepôt qui rend ces cinq indicateurs calculables et **comparables
sur les axes temps, géographie, mode de déplacement et conditions de circulation**.

---

## 2. Architecture

```
sources/                     etl/                        outils/
  baac/2019..2023/*.csv  ──►  01_download.py  ──┐
  referentiel/*.json     ──►  02_etl.py  ──────┤
                                               ▼
                                        PostgreSQL 16 (port 5434)
                                        base dw_accidents
                                        ├── 3 tables de faits
                                        ├── 7 dimensions conformes
                                        ├── etl_run  (traçabilité)
                                        ├── rejet    (lignes écartées)
                                        └── 10 vues ROLAP  ──►  Grafana 11 (port 3000)
```

| Brique | Technologie | Justification |
|---|---|---|
| Entrepôt | PostgreSQL 16.4 (binaires portables) | aucune installation système, `initdb` sans UAC |
| ETL | Python 3.13 + pandas + psycopg 3 | rejouable, `COPY` pour la performance |
| Restitution | Grafana 11.3 (portable) + provisioning YAML | tableau de bord versionné dans le dépôt |
| Analyse | vues SQL (ROLAP) | Grafana n'a pas de couche sémantique : les taux sont calculés côté base |

---

## 3. Prérequis

- Windows 10/11, **aucun droit administrateur**.
- Python 3.11+ avec `pandas`, `psycopg[binary]`, `matplotlib` (optionnel : `python-pptx`).
- Les binaires `tools/pgsql` et `grafana` sont déjà présents dans le dépôt (versions portables).

```powershell
python -m pip install --user pandas "psycopg[binary]" matplotlib python-pptx
```

Aucun service Windows n'est installé : tout tourne en processus utilisateur, sur des ports
non standard (**5434** pour PostgreSQL, **3000** pour Grafana) afin de cohabiter avec une
installation existante.

---

## 4. Démarrage

### 4.1 Tout démarrer (y compris après un redémarrage du PC)

```
demarrer.bat
```

Après un redémarrage de la machine, **rien n'est à réinstaller ni à recharger** :
les données sont persistées dans `tools\pgdata` et les tableaux de bord sont
provisionnés depuis `grafana\dashboards`. Il suffit de double-cliquer sur
`demarrer.bat` (le script est idempotent : si un service tourne déjà, il le signale
et ne le relance pas). Compter une quinzaine de secondes avant que le navigateur
ne s'ouvre.

Le script démarre PostgreSQL, démarre Grafana, puis ouvre
<http://localhost:3000/d/p2-accidents>. L'accès est **anonyme en lecture seule**
(Viewer), donc aucune connexion n'est nécessaire pour la démonstration ;
l'administration reste accessible avec `admin` / `admin`.

### 4.2 Recharger l'entrepôt de zéro (démonstration de rejouabilité)

```
recharger_donnees.bat
```

Étapes exécutées : téléchargement des sources → `02_etl.py --reinit` (reconstruction du
schéma, chargement, contrôles) → application des vues. Durée observée : **≈ 2 min 40 s**.

### 4.3 Arrêter

```
arreter.bat
```

### 4.4 Commandes manuelles

```powershell
# PostgreSQL
tools\pgsql\bin\pg_ctl.exe -D tools\pgdata -o "-p 5434" start
tools\pgsql\bin\psql.exe -h 127.0.0.1 -p 5434 -U postgres -d dw_accidents

# Grafana
grafana\bin\grafana.exe server --homepath C:\Users\print-shop\p2-bi\grafana

# ETL (toutes années, ou un sous-ensemble)
python etl\01_download.py
python etl\02_etl.py --reinit
python etl\02_etl.py --annees 2022 2023

# Vues d'analyse
tools\pgsql\bin\psql.exe -h 127.0.0.1 -p 5434 -U postgres -d dw_accidents -f sql\02_vues.sql

# Vérifications
python etl\99_verif_dashboard.py     # rejoue les requêtes des panneaux en SQL direct
python etl\98_verif_grafana.py       # rejoue les mêmes requêtes via l'API Grafana

# Documentation / figures
python etl\96_schema_image.py        # docs/img/00_modele*.png
python etl\97_graphiques.py          # docs/img/01..03_*.png
python etl\94_rapport.py             # docs/rapport_p2_securite_routiere.docx (puis export PDF)
python etl\93_soutenance.py          # docs/soutenance_finale.pptx (12 slides)
python etl\95_slides.py              # docs/soutenance_point_avancement.pptx (archive)
```

La base `dw_accidents` est créée une seule fois :

```powershell
tools\pgsql\bin\createdb.exe -h 127.0.0.1 -p 5434 -U postgres dw_accidents
```

---

## 5. Modèle de données — constellation

Trois processus de mesure aux **grains irréductibles** justifient la constellation
(et non une étoile unique, qui forcerait soit à sur-compter les tués, soit à perdre la
population) :

| Table de faits | Grain | Mesures | Lignes |
|---|---|---|---:|
| `fait_accidents` | 1 ligne = 1 accident | tués, blessés graves/légers, indemnes, usagers, véhicules (additives) | 273 226 |
| `fait_usagers` | 1 ligne = 1 usager impliqué | âge (non additive), gravité, rôle, mode | 619 971 |
| `fait_population` | 1 commune × 1 année | population (semi-additive) | 174 850 |

Dimensions : `dim_temps` (1 826), `dim_heure` (24), `dim_geo` **SCD2** (34 970),
`dim_conditions` junk (2 024), `dim_usager_cat` rôle (4), `dim_mode` catv → mode (41),
`dim_gravite` (4).

![Modèle en constellation](docs/img/00_modele.png)

Détail des colonnes, hiérarchies, additivité et règles de gestion :
[`docs/dictionnaire_donnees.md`](docs/dictionnaire_donnees.md) ·
justification du modèle : [`docs/modele.md`](docs/modele.md).

---

## 6. ETL — rejouable et contrôlé

`etl/02_etl.py` s'exécute en 6 étapes : lecture → dimensions de référence →
transformation → chargement des faits → journal des rejets → contrôles.

| Exigence | Mise en œuvre |
|---|---|
| Rejouable | `TRUNCATE` + `COPY` ; `--reinit` reconstruit le schéma ; aucune dépendance à un état antérieur |
| Dimensions avant faits | `dim_*` chargées puis faits, contraintes FK actives |
| Clés de substitution | `id_geo` SERIAL, `id_conditions` SERIAL, `id_usager` = `Num_Acc`×1000 + rang |
| Doublons | `Num_Acc` (accidents) et `(Num_Acc, num_veh)` (véhicules) dédoublonnés, occurrences suivantes journalisées |
| Manquants / formats | encodage détecté (UTF-8 → CP1252 → latin-1), dates rejetées si invalides, `catu`/`catv`/`grav` manquants valorisés |
| Lignes rejetées identifiées | table `rejet` (étape, source, clé, motif) — **55 rejets** |
| Traçabilité | table `etl_run` : années, volumes lus/chargés, rejets, durée, statut |

**Résultat du dernier chargement** (`etl_run`) : 1 649 630 lignes lues,
893 197 chargées, 55 rejets, **écart de réconciliation des tués = 0**, durée 02:39.

### 6.1 Deux corrections de fond

1. **Rupture de nomenclature 2019** — depuis 2019, `catu` ne code plus la catégorie
   d'usager mais le **rôle** (1 conducteur, 2 passager, 3 piéton). La catégorie de
   véhicule est dans `catv` (fichier `vehicules`). L'ETL joint donc
   `usagers × vehicules` sur `(Num_Acc, num_veh)` : **100 % des usagers** sont résolus,
   et `dim_mode` porte la hiérarchie `catv → mode` (12 modalités).
2. **Dérive de schéma 2022** — la clé s'appelle `Accident_Id` au lieu de `Num_Acc` ;
   renommage automatique.

---

## 7. Résultats

![Accidents et tués par an](docs/img/01_annuel.png)

![Tués par mode de déplacement](docs/img/02_modes.png)

| Année | Accidents | Tués |
|---|---:|---:|
| 2019 | 58 840 | 3 498 |
| 2020 | 47 744 | 2 780 |
| 2021 | 56 518 | 3 219 |
| 2022 | 55 302 | 3 550 |
| 2023 | 54 822 | 3 398 |

- **16 445 tués**, 95 257 blessés graves, 247 097 blessés légers sur la période.
- La chute de 2020 est conjoncturelle (confinements), pas structurelle : le niveau de
  2023 reste proche de 2019.
- **Véhicule léger** : 7 916 tués (48 %) ; **deux-roues motorisé** : 3 847 tués
  pour seulement 105 k usagers — le mode le plus létal ; **piéton** : 2 430 tués.
- Le taux de gravité est stable autour de **6 %** (tués / accidents).

---

## 8. Tableau de bord

11 panneaux, chacun répond à une question de la section 1, avec deux variables
(`annee`, `mode`) et un jeu de vues ROLAP :
<http://localhost:3000/d/p2-accidents>

| Panneau | Question |
|---|---|
| 4 statistiques (accidents, tués, blessés graves, taux de gravité) | Q1, Q2 |
| Série mensuelle accidents / tués | Q1 (saisonnalité) |
| Jauge « part des accidents de nuit » | Q5 |
| Barres « top 15 départements » | Q4 |
| Barres « tués pour 100 000 hab. » | Q4 |
| Camembert « usagers par mode » | Q3 |
| Histogramme « accidents par heure » | Q5 |
| Table de drill-across | Q1–Q5 |

Les taux sont **recalculés** dans les vues (`sql/02_vues.sql`), jamais moyennés :
pas d'erreur de moyenne de moyennes.

---

## 9. Validation

| Contrôle | Résultat |
|---|---|
| Réconciliation `fait_accidents.nb_tues` vs `fait_usagers` (gravité = 2) | **écart = 0** (16 445) |
| Totaux annuels vs publications ONISR (2019, 2020, 2023) | conformes |
| Requêtes des 10 panneaux rejouées en SQL direct (`99_verif_dashboard.py`) | 10 OK / 0 erreur |
| Requêtes des 10 panneaux rejouées via l'API Grafana (`98_verif_grafana.py`) | 10 OK / 0 erreur |
| Rejeu complet du chargement | volumes identiques, `etl_run` = OK |

---

## 10. Limites connues

1. **Population** : référentiel geo.api.gouv.fr courant répliqué sur 2019-2023 → les taux
   pour 100 000 hab. sont indicatifs (les populations légales millésimées INSEE corrigeront
   le biais). Les petits départements (Lozère, Cher, Jura) remontent artificiellement.
2. **SCD2** : mécanisme opérationnel (empreinte MD5 + fermeture de version) mais 0 version
   créée, le référentiel n'étant disponible qu'en un seul snapshot.
3. **Géographie** : 3 731 accidents (1,4 %, dont 2 782 codes vides) ne sont pas résolus et
   sont rattachés à `00000 / Commune inconnue`, exclus des classements.
4. **Périmètre** : les collectivités d'outre-mer hors des 101 départements (977, 978, 986,
   988) sont chargées mais exclues des taux.
5. Pas de flux incrémental (full refresh) : suffisant pour un historique figé, à faire
   évoluer pour un usage quotidien.

---

## 11. Organisation du dépôt

```
p2-bi/
├── demarrer.bat / arreter.bat / recharger_donnees.bat
├── sources/            # CSV BAAC 2019-2023 + référentiels JSON (non versionnés)
├── etl/
│   ├── 01_download.py       # téléchargement et contrôle des sources
│   ├── 02_etl.py            # ETL rejouable (dimensions → faits, rejets, contrôles)
│   ├── 94_rapport.py        # génère le rapport DOCX (export PDF via Word)
│   ├── 93_soutenance.py     # génère la soutenance finale (12 slides)
│   ├── 95_slides.py         # génère le point d'avancement (5 slides, archive)
│   ├── 96_schema_image.py   # schéma du modèle (formats document et slide)
│   ├── 97_graphiques.py     # figures du rapport / de la soutenance
│   ├── 98_verif_grafana.py  # validation via l'API Grafana
│   └── 99_verif_dashboard.py# validation SQL des panneaux
├── sql/
│   ├── 01_schema.sql        # DDL constellation + etl_run + rejet
│   └── 02_vues.sql          # 10 vues ROLAP
├── grafana/
│   ├── conf/custom.ini      # accès anonyme Viewer, analytics désactivées
│   ├── conf/provisioning/   # datasource + dashboard
│   └── dashboards/p2-accidents.json
├── docs/
│   ├── rapport_p2_securite_routiere.pdf   # rapport de projet (livrable, 8 pages)
│   ├── rapport_p2_securite_routiere.docx   # source du rapport (généré par 94_rapport.py)
│   ├── dictionnaire_donnees.md   # dictionnaire complet (livrable)
│   ├── modele.md                 # justification + diagrammes Mermaid
│   ├── profil_qualite.md         # généré par l'ETL
│   ├── soutenance_finale.pptx    # support de soutenance (12 slides)
│   ├── soutenance_point_avancement.pptx   # point d'avancement (5 slides, archive)
│   └── img/                      # 00_modele, 00_modele_slide, 01..03, 10_dashboard, slides_finale/*.png
└── tools/              # PostgreSQL 16.4 portable + pgdata
```

---

## 12. Équipe et planning

Équipe de 2 — Ala Jamli (sources, modèle dimensionnel, ETL, indicateurs) et
Mohamed Dhia Khammar (tableau de bord, validation, documentation) ; architecture,
rapport et soutenance en binôme.

| Échéance | Livrable |
|---|---|
| 25/11/2026 | version exécutable + point d'avancement (~60 %) |
| 04/12/2026 | rapport ≤ 10 pages |
| 07-11/12/2026 | soutenance (10 min + 5 min de questions) |

Support de soutenance : `docs/soutenance_finale.pptx` (12 slides), régénérable par
`python etl\93_soutenance.py` ; aperçu PNG de chaque slide dans `docs/img/slides_finale/`
et contrôle géométrique avec `python etl\_check_slides.py docs\soutenance_finale.pptx`.

**Reste à faire** : répétition de la soutenance (10 min), populations légales millésimées,
jeu de tests de non-régression automatisés.
