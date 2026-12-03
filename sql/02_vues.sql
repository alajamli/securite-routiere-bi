-- =====================================================================
-- COUCHE D'ANALYSE (ROLAP) - vues consommees par Grafana
-- Chaque vue = un indicateur du cahier des charges
-- =====================================================================

-- I1 + I2 + I3 : accidents, tues, blesses, taux de gravite par annee
CREATE OR REPLACE VIEW v_kpi_annee AS
SELECT t.annee,
       COUNT(*)                                                  AS nb_accidents,
       SUM(f.nb_tues)                                            AS nb_tues,
       SUM(f.nb_blesses_graves)                                  AS nb_blesses_graves,
       SUM(f.nb_blesses_legers)                                  AS nb_blesses_legers,
       SUM(f.nb_usagers)                                         AS nb_usagers,
       ROUND(SUM(f.nb_tues)::numeric / NULLIF(COUNT(*), 0) * 100, 2) AS taux_gravite_pct
FROM fait_accidents f
JOIN dim_temps t ON t.id_temps = f.id_temps
GROUP BY t.annee;

-- I1 : evolution mensuelle (hierarchie Temps : Mois > Annee)
CREATE OR REPLACE VIEW v_accidents_mois AS
SELECT make_date(t.annee, t.mois, 1) AS time,
       t.annee,
       t.mois,
       t.lib_mois,
       COUNT(*)         AS nb_accidents,
       SUM(f.nb_tues)   AS nb_tues
FROM fait_accidents f
JOIN dim_temps t ON t.id_temps = f.id_temps
GROUP BY t.annee, t.mois, t.lib_mois;

-- I4 : accidents par departement (hierarchie Geo : Commune > Dept > Region)
CREATE OR REPLACE VIEW v_accidents_departement AS
SELECT t.annee,
       g.code_departement,
       g.nom_departement,
       g.nom_region,
       COUNT(*)                     AS nb_accidents,
       SUM(f.nb_tues)               AS nb_tues,
       SUM(f.nb_blesses_graves)     AS nb_blesses_graves
FROM fait_accidents f
JOIN dim_temps t ON t.id_temps = f.id_temps
JOIN dim_geo   g ON g.id_geo   = f.id_geo
GROUP BY t.annee, g.code_departement, g.nom_departement, g.nom_region;

-- I5 : taux pour 100 000 habitants = DRILL-ACROSS accidents x population
--      (mesure NON ADDITIVE : on ne somme jamais des taux)
CREATE OR REPLACE VIEW v_taux_100k AS
WITH acc AS (
    SELECT t.annee,
           g.code_departement,
           g.nom_departement,
           COUNT(*)         AS nb_accidents,
           SUM(f.nb_tues)   AS nb_tues
    FROM fait_accidents f
    JOIN dim_temps t ON t.id_temps = f.id_temps
    JOIN dim_geo   g ON g.id_geo   = f.id_geo
    GROUP BY t.annee, g.code_departement, g.nom_departement
),
pop AS (
    SELECT g.code_departement,
           p.annee,
           SUM(p.population) AS population
    FROM fait_population p
    JOIN dim_geo g ON g.id_geo = p.id_geo
    WHERE g.est_perimetre
    GROUP BY g.code_departement, p.annee
)
SELECT a.annee,
       a.code_departement,
       a.nom_departement,
       a.nb_accidents,
       a.nb_tues,
       p.population,
       ROUND(a.nb_tues::numeric      * 100000 / NULLIF(p.population, 0), 1) AS taux_tues_100k,
       ROUND(a.nb_accidents::numeric * 100000 / NULLIF(p.population, 0), 1) AS taux_accidents_100k
FROM acc a
JOIN pop p ON p.code_departement = a.code_departement AND p.annee = a.annee
WHERE p.population > 0
  AND a.code_departement <> '00';

-- I6 : repartition par mode de deplacement (axe categorie)
--      le mode provient de dim_mode (hierarchie catv -> mode)
CREATE OR REPLACE VIEW v_usagers_mode AS
SELECT t.annee,
       m.mode,
       COUNT(DISTINCT u.id_accident)                    AS nb_accidents,
       COUNT(*)                                         AS nb_usagers,
       COUNT(*) FILTER (WHERE u.id_gravite = 2)         AS nb_tues,
       COUNT(*) FILTER (WHERE u.id_gravite = 3)         AS nb_blesses_graves
FROM fait_usagers u
JOIN dim_mode  m ON m.id_mode  = u.id_mode
JOIN dim_temps t ON t.id_temps = u.id_temps
GROUP BY t.annee, m.mode;

-- I6 bis : repartition par role (conducteur / passager / pieton)
CREATE OR REPLACE VIEW v_usagers_role AS
SELECT t.annee,
       c.libelle                                        AS role,
       COUNT(DISTINCT u.id_accident)                    AS nb_accidents,
       COUNT(*)                                         AS nb_usagers,
       COUNT(*) FILTER (WHERE u.id_gravite = 2)         AS nb_tues,
       COUNT(*) FILTER (WHERE u.id_gravite = 3)         AS nb_blesses_graves
FROM fait_usagers u
JOIN dim_usager_cat c ON c.id_cat   = u.id_cat
JOIN dim_temps      t ON t.id_temps = u.id_temps
GROUP BY t.annee, c.libelle;

-- I7 : part des accidents de nuit
CREATE OR REPLACE VIEW v_part_nuit AS
SELECT t.annee,
       COUNT(*)                                                   AS nb_accidents,
       COUNT(*) FILTER (WHERE h.tranche = 'Nuit')                  AS nb_nuit,
       ROUND(100.0 * COUNT(*) FILTER (WHERE h.tranche = 'Nuit')
             / NULLIF(COUNT(*), 0), 1)                             AS part_nuit_pct
FROM fait_accidents f
JOIN dim_temps t ON t.id_temps = f.id_temps
JOIN dim_heure h ON h.id_heure = f.id_heure
GROUP BY t.annee;

-- I8 : carte de chaleur heure x jour de la semaine
CREATE OR REPLACE VIEW v_heatmap_heure_jour AS
SELECT t.annee,
       EXTRACT(ISODOW FROM t.date_complete)::int AS jour_num,
       t.lib_jour_semaine,
       h.heure,
       COUNT(*)       AS nb_accidents
FROM fait_accidents f
JOIN dim_temps t ON t.id_temps = f.id_temps
JOIN dim_heure h ON h.id_heure = f.id_heure
GROUP BY t.annee, jour_num, t.lib_jour_semaine, h.heure;

-- I9 : gravite par tranche d'age (mesure non additive : ages)
CREATE OR REPLACE VIEW v_gravite_age AS
SELECT t.annee,
       CASE WHEN u.age IS NULL THEN 'Inconnu'
            WHEN u.age < 15  THEN '00-14'
            WHEN u.age < 25  THEN '15-24'
            WHEN u.age < 35  THEN '25-34'
            WHEN u.age < 45  THEN '35-44'
            WHEN u.age < 55  THEN '45-54'
            WHEN u.age < 65  THEN '55-64'
            WHEN u.age < 75  THEN '65-74'
            ELSE '75+' END          AS tranche_age,
       dg.libelle                   AS gravite,
       COUNT(*)                     AS nb_usagers
FROM fait_usagers u
JOIN dim_temps   t  ON t.id_temps   = u.id_temps
JOIN dim_gravite dg ON dg.id_gravite = u.id_gravite
GROUP BY t.annee, tranche_age, dg.libelle;

-- Vue de synthese "derniere annee" pour les cartes KPI
CREATE OR REPLACE VIEW v_synthese AS
SELECT k.*,
       ROUND(k.nb_tues::numeric / NULLIF(k.nb_accidents, 0), 3) AS tues_par_accident
FROM v_kpi_annee k;
