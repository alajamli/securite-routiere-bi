-- =====================================================================
-- PROJET BI - SECURITE ROUTIERE FRANCE
-- Entrepot de donnees : modele en CONSTELLATION (ROLAP)
-- Cible : PostgreSQL 16
-- =====================================================================
-- 3 tables de faits  : accidents, usagers, population
-- 6 dimensions       : temps, heure, geo (SCD2), conditions (junk),
--                      role de l'usager (catu), mode de deplacement (catv)
-- + 1 dimension de reference : gravite
-- =====================================================================

DROP TABLE IF EXISTS rejet CASCADE;
DROP TABLE IF EXISTS etl_run CASCADE;
DROP TABLE IF EXISTS fait_population CASCADE;
DROP TABLE IF EXISTS fait_usagers CASCADE;
DROP TABLE IF EXISTS fait_accidents CASCADE;
DROP TABLE IF EXISTS dim_gravite CASCADE;
DROP TABLE IF EXISTS dim_usager_cat CASCADE;
DROP TABLE IF EXISTS dim_mode CASCADE;
DROP TABLE IF EXISTS dim_conditions CASCADE;
DROP TABLE IF EXISTS dim_geo CASCADE;
DROP TABLE IF EXISTS dim_heure CASCADE;
DROP TABLE IF EXISTS dim_temps CASCADE;

-- ---------------------------------------------------------------------
-- DIMENSION TEMPS  (hierarchie : Jour > Mois > Trimestre > Annee > All)
-- ---------------------------------------------------------------------
CREATE TABLE dim_temps (
    id_temps          INTEGER      PRIMARY KEY,          -- AAAAMMJJ
    date_complete     DATE         NOT NULL UNIQUE,
    jour              SMALLINT     NOT NULL,
    mois              SMALLINT     NOT NULL,
    lib_mois          VARCHAR(20)  NOT NULL,
    trimestre         SMALLINT     NOT NULL,
    annee             SMALLINT     NOT NULL,
    num_semaine       SMALLINT     NOT NULL,
    lib_jour_semaine  VARCHAR(20)  NOT NULL,
    est_weekend       BOOLEAN      NOT NULL
);
CREATE INDEX idx_temps_annee ON dim_temps(annee, mois);

-- ---------------------------------------------------------------------
-- DIMENSION HEURE  (hierarchie : Heure > Tranche horaire)
-- ---------------------------------------------------------------------
CREATE TABLE dim_heure (
    id_heure   SMALLINT    PRIMARY KEY,                  -- 0..23
    heure      SMALLINT    NOT NULL,
    lib_heure  VARCHAR(6)  NOT NULL,                     -- 00:00
    tranche    VARCHAR(20) NOT NULL                      -- Nuit / Matin / Apres-midi / Soir
);

-- ---------------------------------------------------------------------
-- DIMENSION GEOGRAPHIE  (SCD Type 2)
-- hierarchie : Commune > Departement > Region > France
-- ---------------------------------------------------------------------
CREATE TABLE dim_geo (
    id_geo            SERIAL       PRIMARY KEY,
    code_commune      VARCHAR(5)   NOT NULL,
    nom_commune       VARCHAR(120) NOT NULL,
    code_departement  VARCHAR(3)   NOT NULL,
    nom_departement   VARCHAR(80)  NOT NULL,
    code_region       VARCHAR(3)   NOT NULL,
    nom_region        VARCHAR(80)  NOT NULL,
    population        INTEGER,
    -- perimetre d'analyse : vrai si le departement fait partie des 101
    -- departements officiels (metropole + DOM). Les collectivites d'outre-mer
    -- (977, 978, 986, 988...) restent chargees mais hors perimetre des taux.
    est_perimetre     BOOLEAN      NOT NULL DEFAULT TRUE,
    -- colonnes SCD2
    version           SMALLINT     NOT NULL DEFAULT 1,
    date_debut        DATE         NOT NULL,
    date_fin          DATE,
    est_courant       BOOLEAN      NOT NULL DEFAULT TRUE,
    empreinte         VARCHAR(32),
    CONSTRAINT uq_geo_version UNIQUE (code_commune, version)
);
CREATE INDEX idx_geo_dept     ON dim_geo(code_departement);
CREATE INDEX idx_geo_courant  ON dim_geo(code_commune) WHERE est_courant;

-- ---------------------------------------------------------------------
-- DIMENSION JUNK : conditions de circulation
-- regroupe les drapeaux a faible cardinalite (lum, atm, agg, int, catr)
-- ---------------------------------------------------------------------
CREATE TABLE dim_conditions (
    id_conditions  SERIAL       PRIMARY KEY,
    lum            SMALLINT,
    lib_lum        VARCHAR(50),
    atm            SMALLINT,
    lib_atm        VARCHAR(50),
    agg            SMALLINT,
    lib_agg        VARCHAR(40),
    int_code       SMALLINT,
    lib_int        VARCHAR(50),
    catr           SMALLINT,
    lib_catr       VARCHAR(60),
    CONSTRAINT uq_conditions UNIQUE (lum, atm, agg, int_code, catr)
);

-- ---------------------------------------------------------------------
-- DIMENSION ROLE DE L'USAGER  (catu depuis 2019 : 1 conducteur, 2 passager, 3 pieton)
-- ---------------------------------------------------------------------
CREATE TABLE dim_usager_cat (
    id_cat     SMALLINT     PRIMARY KEY,
    code_catu  SMALLINT     NOT NULL,
    libelle    VARCHAR(30)  NOT NULL
);

-- ---------------------------------------------------------------------
-- DIMENSION MODE DE DEPLACEMENT
-- hierarchie : Categorie de vehicule (catv) > Mode de deplacement
-- construit par jointure usagers x vehicules (le format 2019+ ne porte
-- plus la categorie d'usager : elle est dans le fichier vehicules)
-- ---------------------------------------------------------------------
CREATE TABLE dim_mode (
    id_mode       SMALLINT     PRIMARY KEY,
    libelle_catv  VARCHAR(80)  NOT NULL,
    mode          VARCHAR(40)  NOT NULL
);

-- ---------------------------------------------------------------------
-- DIMENSION GRAVITE
-- ---------------------------------------------------------------------
CREATE TABLE dim_gravite (
    id_gravite SMALLINT     PRIMARY KEY,
    code       SMALLINT     NOT NULL,
    libelle    VARCHAR(40)  NOT NULL
);

-- ---------------------------------------------------------------------
-- FAIT 1 : ACCIDENTS  (evenementiel, granularite = 1 ligne par accident)
-- mesures additives : nb_tues, nb_blesses_graves, nb_blesses_legers,
--                     nb_indemnes, nb_usagers, nb_vehicules
-- ---------------------------------------------------------------------
CREATE TABLE fait_accidents (
    id_accident        BIGINT   PRIMARY KEY,
    id_temps           INTEGER  NOT NULL REFERENCES dim_temps(id_temps),
    id_heure           SMALLINT NOT NULL REFERENCES dim_heure(id_heure),
    id_geo             INTEGER  NOT NULL REFERENCES dim_geo(id_geo),
    id_conditions      INTEGER  NOT NULL REFERENCES dim_conditions(id_conditions),
    nb_tues            SMALLINT NOT NULL DEFAULT 0,
    nb_blesses_graves  SMALLINT NOT NULL DEFAULT 0,
    nb_blesses_legers  SMALLINT NOT NULL DEFAULT 0,
    nb_indemnes        SMALLINT NOT NULL DEFAULT 0,
    nb_usagers         SMALLINT NOT NULL DEFAULT 0,
    nb_vehicules       SMALLINT NOT NULL DEFAULT 0
);
CREATE INDEX idx_fa_temps ON fait_accidents(id_temps);
CREATE INDEX idx_fa_geo   ON fait_accidents(id_geo);
CREATE INDEX idx_fa_cond  ON fait_accidents(id_conditions);

-- ---------------------------------------------------------------------
-- FAIT 2 : USAGERS  (evenementiel, granularite = 1 ligne par usager)
-- mesures : age (non additive), indicateurs de gravite
-- ---------------------------------------------------------------------
CREATE TABLE fait_usagers (
    id_usager    BIGINT   PRIMARY KEY,
    id_accident  BIGINT   NOT NULL REFERENCES fait_accidents(id_accident),
    id_temps     INTEGER  NOT NULL REFERENCES dim_temps(id_temps),
    id_heure     SMALLINT NOT NULL REFERENCES dim_heure(id_heure),
    id_geo       INTEGER  NOT NULL REFERENCES dim_geo(id_geo),
    id_cat       SMALLINT NOT NULL REFERENCES dim_usager_cat(id_cat),
    id_mode      SMALLINT NOT NULL REFERENCES dim_mode(id_mode),
    id_gravite   SMALLINT NOT NULL REFERENCES dim_gravite(id_gravite),
    age          SMALLINT,
    an_nais      SMALLINT,
    sexe         CHAR(1)
);
CREATE INDEX idx_fu_acc  ON fait_usagers(id_accident);
CREATE INDEX idx_fu_cat  ON fait_usagers(id_cat);
CREATE INDEX idx_fu_mode ON fait_usagers(id_mode);
CREATE INDEX idx_fu_geo  ON fait_usagers(id_geo);

-- ---------------------------------------------------------------------
-- FAIT 3 : POPULATION  (fait d'etat annuel, mesure SEMI-ADDITIVE)
-- granularite = commune x annee
-- ---------------------------------------------------------------------
CREATE TABLE fait_population (
    id_geo      INTEGER  NOT NULL REFERENCES dim_geo(id_geo),
    annee       SMALLINT NOT NULL,
    population  INTEGER  NOT NULL,
    PRIMARY KEY (id_geo, annee)
);

-- ---------------------------------------------------------------------
-- QUALITE / TRAÇABILITE
-- ---------------------------------------------------------------------
CREATE TABLE etl_run (
    id_run            SERIAL      PRIMARY KEY,
    debut             TIMESTAMP   NOT NULL DEFAULT clock_timestamp(),
    fin               TIMESTAMP,
    statut            VARCHAR(20) NOT NULL DEFAULT 'EN_COURS',
    annees            VARCHAR(200),
    nb_lignes_lues    INTEGER DEFAULT 0,
    nb_lignes_chargees INTEGER DEFAULT 0,
    nb_rejets         INTEGER DEFAULT 0,
    message           TEXT
);

CREATE TABLE rejet (
    id_rejet  SERIAL     PRIMARY KEY,
    id_run    INTEGER    REFERENCES etl_run(id_run),
    etape     VARCHAR(40) NOT NULL,
    source    VARCHAR(80),
    cle       VARCHAR(80),
    motif     VARCHAR(200) NOT NULL,
    valeur    TEXT,
    cree_le   TIMESTAMP  NOT NULL DEFAULT now()
);
CREATE INDEX idx_rejet_run ON rejet(id_run);
