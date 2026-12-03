# Dictionnaire des données — Entrepôt « Sécurité routière en France »

> Projet BI — IITWM 2026-2027 — Thème P2 (accidents corporels de la circulation)
> Cible : PostgreSQL 16 — Base `dw_accidents` — Modèle en **constellation**
> Dernière génération : 25/11/2026 (jeu de données 2019-2023)

---

## 1. Vue d'ensemble

| Bloc | Objet | Volume |
|---|---|---:|
| Sources | 4 fichiers BAAC × 5 années + 3 référentiels géographiques | 1 649 630 lignes lues |
| Faits | `fait_accidents`, `fait_usagers`, `fait_population` | 273 226 / 619 971 / 174 850 |
| Dimensions | `dim_temps`, `dim_heure`, `dim_geo`, `dim_conditions`, `dim_usager_cat`, `dim_mode`, `dim_gravite` | 1 826 / 24 / 34 970 / 2 024 / 4 / 41 / 4 |
| Qualité | `etl_run` (traçabilité), `rejet` (lignes écartées) | 1 exécution / 55 rejets |

Le modèle est une **constellation** : trois tables de faits partagent un noyau de
dimensions conformes (`dim_temps`, `dim_heure`, `dim_geo`). Ce choix est justifié
par trois processus de mesure de granularités différentes (accident, usager,
population annuelle) qui doivent rester comparables sur les mêmes axes d'analyse.

---

## 2. Sources

| Source | Producteur | Licence | Période | Volume | Format |
|---|---|---|---|---|---|
| Bases annuelles des accidents corporels (BAAC) — fichiers `caract`, `lieux`, `vehicules`, `usagers` | ONISR / data.gouv.fr | Licence Ouverte 2.0 (Etalab) | 2019 → 2023 | 18 CSV, 195 Mo | CSV `;`, UTF-8 et latin-1 mélangés |
| Référentiel communes (nom, département, région, population) | geo.api.gouv.fr (INSEE) | Licence Ouverte 2.0 | snapshot courant | 34 969 communes | JSON |
| Référentiel départements | geo.api.gouv.fr | Licence Ouverte 2.0 | snapshot courant | 101 | JSON |
| Référentiel régions | geo.api.gouv.fr | Licence Ouverte 2.0 | snapshot courant | 18 | JSON |

**Qualité constatée à la source** (détail : `docs/profil_qualite.md`) :

- deux orthographes de fichier (`caract...` / `carcteristiques...`) selon l'année ;
- encodages hétérogènes (UTF-8, latin-1) dans un même millésime ;
- **dérive de schéma** : le fichier 2022 nomme la clé `Accident_Id` au lieu de `Num_Acc` ;
- **rupture de nomenclature en 2019** : `catu` ne décrit plus la catégorie d'usager
  mais le **rôle** (1 conducteur, 2 passager, 3 piéton) ; la catégorie de véhicule
  est portée par `catv` dans le fichier `vehicules` ;
- codes commune non résolus : arrondissements municipaux (Paris, Lyon, Marseille),
  communes fusionnées, codes vides.

---

## 3. Tables de faits

### 3.1 `fait_accidents` — 273 226 lignes

**Grain** : une ligne = **un accident corporel** (clé métier `Num_Acc`).

| Colonne | Type | Clé | Description |
|---|---|---|---|
| `id_accident` | BIGINT | PK | Clé métier `Num_Acc` (implicite, conservée pour la réconciliation) |
| `id_temps` | INTEGER | FK → `dim_temps` | Date de l'accident (AAAAMMJJ) |
| `id_heure` | SMALLINT | FK → `dim_heure` | Heure pleine (0-23) |
| `id_geo` | INTEGER | FK → `dim_geo` | Commune de l'accident (version courante) |
| `id_conditions` | INTEGER | FK → `dim_conditions` | Combinaison lumière / météo / agglomération / intersection / voirie |
| `nb_tues` | SMALLINT | mesure | Usagers décédés (grav = 2) |
| `nb_blesses_graves` | SMALLINT | mesure | Blessés hospitalisés (grav = 3) |
| `nb_blesses_legers` | SMALLINT | mesure | Blessés légers (grav = 4) |
| `nb_indemnes` | SMALLINT | mesure | Usagers indemnes (grav = 1) |
| `nb_usagers` | SMALLINT | mesure | Nombre total d'usagers impliqués |
| `nb_vehicules` | SMALLINT | mesure | Nombre de véhicules impliqués |

### 3.2 `fait_usagers` — 619 971 lignes

**Grain** : une ligne = **un usager impliqué** dans un accident.

| Colonne | Type | Clé | Description |
|---|---|---|---|
| `id_usager` | BIGINT | PK | Surrogate key = `Num_Acc` × 1000 + rang de l'usager |
| `id_accident` | BIGINT | FK → `fait_accidents` | Accident de rattachement |
| `id_temps` | INTEGER | FK → `dim_temps` | Date (dégénérée depuis l'accident) |
| `id_heure` | SMALLINT | FK → `dim_heure` | Heure (dégénérée) |
| `id_geo` | INTEGER | FK → `dim_geo` | Commune (dégénérée) |
| `id_cat` | SMALLINT | FK → `dim_usager_cat` | Rôle : conducteur / passager / piéton |
| `id_mode` | SMALLINT | FK → `dim_mode` | Mode de déplacement (issu de `catv`) |
| `id_gravite` | SMALLINT | FK → `dim_gravite` | Gravité : indemne / tué / blessé grave / blessé léger |
| `age` | SMALLINT | mesure non additive | Âge calculé à la date de l'accident (NULL si hors [0;110]) |
| `an_nais` | SMALLINT | attribut | Année de naissance d'origine |
| `sexe` | CHAR(1) | attribut | `M` / `F` (NULL si non renseigné) |

### 3.3 `fait_population` — 174 850 lignes

**Grain** : une ligne = **une commune × une année** (fait d'état, snapshot).

| Colonne | Type | Clé | Description |
|---|---|---|---|
| `id_geo` | INTEGER | PK (1/2) FK → `dim_geo` | Commune |
| `annee` | SMALLINT | PK (2/2) | Année de référence |
| `population` | INTEGER | mesure **semi-additive** | Population légale |

> La population ne s'additionne que sur l'axe géographique, jamais sur l'axe
> temporel : on ne somme pas la population 2019 et 2023 d'une même commune.

---

## 4. Dimensions

### 4.1 `dim_temps` — 1 826 lignes (2019-01-01 → 2023-12-31)

| Colonne | Type | Description |
|---|---|---|
| `id_temps` | INTEGER (PK) | Clé intelligente AAAAMMJJ |
| `date_complete` | DATE | Date calendaire (unique) |
| `jour` | SMALLINT | Jour du mois |
| `mois` | SMALLINT | Mois (1-12) |
| `lib_mois` | VARCHAR(20) | Libellé du mois |
| `trimestre` | SMALLINT | Trimestre (1-4) |
| `annee` | SMALLINT | Année |
| `num_semaine` | SMALLINT | Numéro de semaine ISO |
| `lib_jour_semaine` | VARCHAR(20) | Libellé du jour |
| `est_weekend` | BOOLEAN | Samedi / dimanche |

**Hiérarchie** : Jour → Semaine → Mois → Trimestre → Année → Tous.

### 4.2 `dim_heure` — 24 lignes

| Colonne | Type | Description |
|---|---|---|
| `id_heure` | SMALLINT (PK) | Heure 0-23 |
| `heure` | SMALLINT | Heure |
| `lib_heure` | VARCHAR(6) | `HH:00` |
| `tranche` | VARCHAR(20) | Nuit (22h-6h) / Matin / Après-midi / Soir |

**Hiérarchie** : Heure → Tranche horaire.

### 4.3 `dim_geo` — 34 970 lignes (SCD Type 2)

| Colonne | Type | Description |
|---|---|---|
| `id_geo` | SERIAL (PK) | Clé de substitution (une par version) |
| `code_commune` | VARCHAR(5) | Code INSEE |
| `nom_commune` | VARCHAR(120) | Libellé |
| `code_departement` / `nom_departement` | VARCHAR | Département |
| `code_region` / `nom_region` | VARCHAR | Région |
| `population` | INTEGER | Population du snapshot (attribut dégénéré) |
| `est_perimetre` | BOOLEAN | Vrai si le département appartient aux 101 départements officiels |
| `version` | SMALLINT | Numéro de version SCD2 |
| `date_debut` / `date_fin` | DATE | Validité de la version |
| `est_courant` | BOOLEAN | Version active |
| `empreinte` | VARCHAR(32) | MD5 des attributs, détecte les changements |

**Hiérarchie** : Commune → Département → Région → France.

**SCD2** : une nouvelle version (version + 1) est créée si l'empreinte des attributs
change ; l'ancienne est fermée (`est_courant = false`, `date_fin`). Le référentiel
étant un snapshot unique, aucune version 2 n'est produite sur ce chargement : le
mécanisme est en place et sera activé au prochain millésime du référentiel.

Ligne technique `00000 / Commune inconnue` : rattachement des codes non résolus,
`est_perimetre = false`, exclue des classements.

### 4.4 `dim_conditions` — 2 024 lignes (dimension « junk »)

Regroupe cinq drapeaux de faible cardinalité pour éviter de saturer la table de faits.

| Colonne | Type | Description |
|---|---|---|
| `id_conditions` | SERIAL (PK) | Clé de substitution |
| `lum` / `lib_lum` | SMALLINT / VARCHAR | Conditions d'éclairage (1-5) |
| `atm` / `lib_atm` | SMALLINT / VARCHAR | Conditions atmosphériques (1-9) |
| `agg` / `lib_agg` | SMALLINT / VARCHAR | En / hors agglomération |
| `int_code` / `lib_int` | SMALLINT / VARCHAR | Type d'intersection (1-9) |
| `catr` / `lib_catr` | SMALLINT / VARCHAR | Catégorie de route (1-9) |

Contrainte d'unicité sur le quintuplet : une seule ligne par combinaison observée.

### 4.5 `dim_usager_cat` — 4 lignes (rôle)

| id_cat | code_catu | libelle |
|---:|---:|---|
| 1 | 1 | Conducteur |
| 2 | 2 | Passager |
| 3 | 3 | Piéton |
| 9 | 9 | Non renseigné |

### 4.6 `dim_mode` — 41 lignes (hiérarchie `catv` → mode)

| Colonne | Type | Description |
|---|---|---|
| `id_mode` | SMALLINT (PK) | Code `catv` (ou -1 pour le piéton) |
| `libelle_catv` | VARCHAR(80) | Libellé détaillé de la catégorie de véhicule |
| `mode` | VARCHAR(40) | Niveau d'agrégation (12 modalités) |

| Mode | Codes `catv` regroupés |
|---|---|
| Piéton | -1 (ligne technique) |
| Vélo | 1, 60, 80 |
| Deux-roues motorisé | 2, 4, 5, 6, 30, 31, 32, 33, 34, 41, 42, 43 |
| Véhicule léger | 3, 7, 8, 9 |
| Utilitaire | 10, 11, 12 |
| Poids lourd | 13, 14, 15, 16, 17 |
| Transport en commun | 18, 19, 37, 38, 39, 40 |
| Engin spécial | 20 |
| Tracteur agricole | 21 |
| EDP motorisé | 50 |
| Autre véhicule | 35, 36, 99 |
| Non déterminé | 0 |

### 4.7 `dim_gravite` — 4 lignes

| id_gravite | code | libelle |
|---:|---:|---|
| 1 | 1 | Indemne |
| 2 | 2 | Tué |
| 3 | 3 | Blessé hospitalisé |
| 4 | 4 | Blessé léger |

---

## 5. Mesures et additivité

| Mesure | Table | Additive ? | Règle d'agrégation |
|---|---|---|---|
| `nb_accidents` | dérivée (`COUNT(*)`) | Oui | Somme sur tous les axes |
| `nb_tues`, `nb_blesses_graves`, `nb_blesses_legers`, `nb_indemnes` | `fait_accidents` | Oui | Somme sur tous les axes |
| `nb_usagers`, `nb_vehicules` | `fait_accidents` | Oui | Somme sur tous les axes |
| `age` | `fait_usagers` | **Non** | Moyenne / médiane uniquement |
| `population` | `fait_population` | **Semi-additive** | Somme sur la géo, **jamais** sur le temps |
| `taux_gravite_pct` | vue | **Non** | Recalcul : Σ tués / Σ accidents |
| `taux_tues_100k` | vue | **Non** | Recalcul : Σ tués × 100 000 / population |
| `part_nuit_pct` | vue | **Non** | Recalcul : nuit / total |

> Les taux ne sont jamais stockés dans les faits : ils sont recalculés dans les
> vues (`sql/02_vues.sql`) à chaque niveau d'agrégation, ce qui évite l'erreur
> classique de la moyenne de moyennes.

---

## 6. Vues d'analyse (couche ROLAP)

| Vue | Question métier | Grain |
|---|---|---|
| `v_kpi_annee` | Combien d'accidents, de tués et de blessés par an ? | année |
| `v_synthese` | Quelle létalité par accident et par an ? | année |
| `v_accidents_mois` | Comment évolue l'accidentologie mois par mois ? | mois |
| `v_accidents_departement` | Quels territoires concentrent les accidents ? | année × département |
| `v_taux_100k` | Quels départements sont les plus dangereux rapportés à leur population ? | année × département |
| `v_usagers_mode` | Quels modes de déplacement sont les plus touchés ? | année × mode |
| `v_usagers_role` | Conducteurs, passagers ou piétons : qui est tué ? | année × rôle |
| `v_part_nuit` | Quelle est la part des accidents de nuit ? | année |
| `v_heatmap_heure_jour` | À quelles heures et quels jours surviennent les accidents ? | année × jour × heure |
| `v_gravite_age` | Quelles tranches d'âge sont les plus vulnérables ? | année × tranche × gravité |

---

## 7. Règles de gestion et nettoyage

| # | Règle | Traitement |
|---|---|---|
| 1 | Date invalide (jour/mois/année non convertible) | Ligne rejetée (`rejet`) |
| 2 | `Num_Acc` en doublon | Première occurrence conservée, suivantes rejetées |
| 3 | `(Num_Acc, num_veh)` en doublon dans `vehicules` | Première occurrence conservée (55 rejets constatés) |
| 4 | Code commune non résolu | Rattachement à `00000 / Commune inconnue` |
| 5 | Arrondissements municipaux (751xx, 693xx, 132xx) | Rattachement à la commune parente (75056, 69123, 13055) |
| 6 | Âge hors [0;110] ou année de naissance absente | `age = NULL`, l'usager reste chargé |
| 7 | `catu` absent | Rôle 9 « Non renseigné » |
| 8 | `catv` absent ou inconnu | Mode 0 « Non déterminé » |
| 9 | Usager de rôle piéton | Mode -1 « Piéton » (il n'occupe pas de véhicule) |
| 10 | Encodage | Détection automatique UTF-8 → CP1252 → latin-1 |
| 11 | Dérive de schéma 2022 | `Accident_Id` renommé en `Num_Acc` |

**Rejouabilité** : chaque exécution de `etl/02_etl.py` recharge l'entrepôt à
l'identique (TRUNCATE + COPY), journalise une ligne dans `etl_run` et les lignes
écartées dans `rejet`. Le script `--reinit` reconstruit le schéma avant chargement.

---

## 8. Contrôles de cohérence

| Contrôle | Résultat |
|---|---|
| Réconciliation tués : `fait_accidents` vs `fait_usagers` | **écart = 0** (16 445 = 16 445) |
| Accidents chargés vs lignes sources | 273 226 / 273 226 |
| Usagers chargés vs lignes sources | 619 971 / 619 971 |
| Codes commune non résolus | 3 731 accidents (1,4 %) dont 2 782 codes vides |
| Lignes rejetées | 55 (doublons de véhicules) |
| Totaux annuels vs ONISR | 2019 : 58 840 accidents / 3 498 tués — 2020 : 47 744 / 2 780 — 2023 : 54 822 / 3 398 |

---

## 9. Limites documentées

1. **Population** : le référentiel geo.api.gouv.fr est un snapshot courant, répliqué
   sur 2019-2023. Les taux pour 100 000 habitants sont donc indicatifs ; ils
   seront recalculés avec les « populations légales » millésimées INSEE.
2. **SCD2** : aucune version 2 produite faute d'historique du référentiel ; le
   mécanisme est opérationnel (empreinte + fermeture de version).
3. **Périmètre** : les collectivités d'outre-mer hors des 101 départements
   (977, 978, 986, 988) sont chargées mais exclues des classements de taux.
4. **Géographie** : les accidents localisés dans une commune fusionnée non
   présente au référentiel courant sont rattachés à `Commune inconnue`.
