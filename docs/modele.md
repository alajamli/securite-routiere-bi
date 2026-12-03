# Modèle dimensionnel — Constellation

## Pourquoi une constellation ?

Le projet mesure **trois processus de gestion distincts**, à trois granularités
irréductibles l'une à l'autre :

| Processus | Grain | Table de faits |
|---|---|---|
| L'accident corporel | 1 ligne par accident | `fait_accidents` |
| La victime / l'usager | 1 ligne par usager impliqué | `fait_usagers` |
| La démographie communale | 1 ligne par commune et par an | `fait_population` |

Un schéma en étoile unique obligerait soit à dupliquer les accidents sur chaque
usager (et donc à **sur-compter** les tués), soit à perdre la population. La
constellation conserve des grains exacts tout en **partageant les dimensions
conformes** (`dim_temps`, `dim_heure`, `dim_geo`), ce qui autorise des analyses
croisées sans jointure hasardeuse.

## Diagramme

```mermaid
erDiagram
    dim_temps {
        int id_temps PK
        date date_complete
        smallint jour
        smallint mois
        smallint trimestre
        smallint annee
        boolean est_weekend
    }
    dim_heure {
        smallint id_heure PK
        smallint heure
        varchar tranche
    }
    dim_geo {
        int id_geo PK
        varchar code_commune
        varchar code_departement
        varchar code_region
        int population
        smallint version
        boolean est_courant
    }
    dim_conditions {
        int id_conditions PK
        smallint lum
        smallint atm
        smallint agg
        smallint int_code
        smallint catr
    }
    dim_usager_cat {
        smallint id_cat PK
        smallint code_catu
        varchar libelle
    }
    dim_mode {
        smallint id_mode PK
        varchar libelle_catv
        varchar mode
    }
    dim_gravite {
        smallint id_gravite PK
        smallint code
        varchar libelle
    }
    fait_accidents {
        bigint id_accident PK
        int id_temps FK
        smallint id_heure FK
        int id_geo FK
        int id_conditions FK
        smallint nb_tues
        smallint nb_blesses_graves
        smallint nb_blesses_legers
        smallint nb_indemnes
        smallint nb_usagers
        smallint nb_vehicules
    }
    fait_usagers {
        bigint id_usager PK
        bigint id_accident FK
        int id_temps FK
        smallint id_heure FK
        int id_geo FK
        smallint id_cat FK
        smallint id_mode FK
        smallint id_gravite FK
        smallint age
        char sexe
    }
    fait_population {
        int id_geo PK
        smallint annee PK
        int population
    }

    dim_temps      ||--o{ fait_accidents : "date"
    dim_heure      ||--o{ fait_accidents : "heure"
    dim_geo        ||--o{ fait_accidents : "commune"
    dim_conditions ||--o{ fait_accidents : "conditions"

    fait_accidents ||--o{ fait_usagers : "usagers"
    dim_temps      ||--o{ fait_usagers : "date"
    dim_heure      ||--o{ fait_usagers : "heure"
    dim_geo        ||--o{ fait_usagers : "commune"
    dim_usager_cat ||--o{ fait_usagers : "role"
    dim_mode       ||--o{ fait_usagers : "mode"
    dim_gravite    ||--o{ fait_usagers : "gravite"

    dim_geo        ||--o{ fait_population : "commune x annee"
```

## Hiérarchies d'analyse

| Dimension | Hiérarchie | Exemple de forage |
|---|---|---|
| `dim_temps` | Jour → Semaine → Mois → Trimestre → Année | 2023 → T3 → juillet → 14 juillet |
| `dim_heure` | Heure → Tranche horaire | 3 h → Nuit |
| `dim_geo` | Commune → Département → Région → France | Bordeaux → Gironde → Nouvelle-Aquitaine |
| `dim_mode` | Catégorie de véhicule (`catv`) → Mode | Scooter > 125 cm³ → Deux-roues motorisé |
| `dim_conditions` | Éclairage / Météo / Agglomération / Intersection / Voirie | Nuit + pluie + hors agglo |

## SCD Type 2 sur `dim_geo`

`dim_geo` porte `version`, `date_debut`, `date_fin`, `est_courant` et une
`empreinte` MD5 des attributs. À chaque chargement :

1. calcul de l'empreinte de la commune dans le référentiel source ;
2. si l'empreinte diffère de la version courante → fermeture
   (`est_courant = false`, `date_fin = date du jour`) ;
3. insertion d'une version *n+1*.

Les faits pointent vers la **version courante** au moment du chargement ; un
rechargement historique pourra pointer vers la version valide à la date de
l'accident (`date_debut <= date_accident < date_fin`).

## Traçabilité des chargements

```mermaid
erDiagram
    etl_run ||--o{ rejet : "journalise"
    etl_run {
        int id_run PK
        timestamp debut
        timestamp fin
        varchar statut
        int nb_lignes_lues
        int nb_lignes_chargees
        int nb_rejets
        text message
    }
    rejet {
        int id_rejet PK
        int id_run FK
        varchar etape
        varchar source
        varchar cle
        varchar motif
        text valeur
    }
```
