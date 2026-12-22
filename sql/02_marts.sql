-- 02_marts.sql
-- Layer 2 (marts): business-ready summary tables built from stg_flights.
-- Definitions (same as the US DOT):
--   late          = arrived (or departed) 15+ minutes after schedule
--   on-time rate  = share of completed flights (not cancelled, not diverted) that were not late
--   cancel rate   = share of all scheduled flights that were cancelled

-- Carrier names for the two-letter codes in the data.
CREATE OR REPLACE TABLE dim_carrier AS
SELECT * FROM (VALUES
    ('WN','Southwest'), ('DL','Delta'), ('AA','American'), ('UA','United'),
    ('AS','Alaska'), ('B6','JetBlue'), ('F9','Frontier'), ('G4','Allegiant'),
    ('NK','Spirit'), ('OO','SkyWest'), ('YX','Republic'), ('MQ','Envoy'), ('OH','PSA')
) AS t(carrier_code, carrier_name);

-- Flights with a few helper columns, reused by every mart below.
CREATE OR REPLACE VIEW v_flights AS
SELECT f.*,
       COALESCE(c.carrier_name, f.carrier_code)                          AS carrier_name,
       (f.cancelled = 0 AND f.diverted = 0)::INTEGER                     AS completed,
       CASE WHEN f.sched_dep_hour < 5  THEN '0 Red-eye (00-04)'
            WHEN f.sched_dep_hour < 9  THEN '1 Early morning (05-08)'
            WHEN f.sched_dep_hour < 12 THEN '2 Late morning (09-11)'
            WHEN f.sched_dep_hour < 15 THEN '3 Early afternoon (12-14)'
            WHEN f.sched_dep_hour < 18 THEN '4 Late afternoon (15-17)'
            WHEN f.sched_dep_hour < 21 THEN '5 Evening (18-20)'
            ELSE '6 Night (21-23)' END                                   AS dep_time_band,
       f.carrier_delay_min + f.weather_delay_min + f.nas_delay_min
         + f.security_delay_min + f.late_aircraft_delay_min              AS total_cause_min
FROM stg_flights f
LEFT JOIN dim_carrier c USING (carrier_code);

-- 1. Headline KPIs
CREATE OR REPLACE TABLE mart_kpis AS
SELECT COUNT(*)                                                    AS scheduled_flights,
       SUM(cancelled)                                              AS cancelled_flights,
       ROUND(100.0 * AVG(cancelled), 2)                            AS cancel_rate_pct,
       ROUND(100.0 * (1 - AVG(arr_delayed_15) FILTER (WHERE completed = 1)), 1) AS on_time_arrival_pct,
       ROUND(AVG(arr_delay_min) FILTER (WHERE completed = 1 AND arr_delayed_15 = 1), 1) AS avg_minutes_late_when_late,
       ROUND(SUM(total_cause_min) / 60.0)                          AS total_delay_hours,
       COUNT(DISTINCT carrier_code)                                AS airlines,
       COUNT(DISTINCT origin)                                      AS airports
FROM v_flights;

-- 2. Monthly trend
CREATE OR REPLACE TABLE mart_monthly AS
SELECT month,
       COUNT(*)                                                    AS flights,
       ROUND(100.0 * AVG(arr_delayed_15) FILTER (WHERE completed = 1), 1) AS late_arrival_pct,
       ROUND(100.0 * AVG(cancelled), 2)                            AS cancel_rate_pct
FROM v_flights GROUP BY month ORDER BY month;

-- 3. Airline scorecard (airlines with 10,000+ scheduled flights; Spirit had too few in this period)
CREATE OR REPLACE TABLE mart_carrier AS
WITH base AS (
    SELECT carrier_code, carrier_name,
           COUNT(*)                                                AS flights,
           AVG(arr_delayed_15) FILTER (WHERE completed = 1)        AS late_rate,
           AVG(cancelled)                                          AS cancel_rate,
           AVG(arr_delay_min) FILTER (WHERE completed = 1)         AS avg_arr_delay,
           SUM(late_aircraft_delay_min) / NULLIF(SUM(total_cause_min), 0) AS late_aircraft_share,
           SUM(carrier_delay_min)       / NULLIF(SUM(total_cause_min), 0) AS carrier_share
    FROM v_flights GROUP BY ALL
    HAVING COUNT(*) >= 10000
)
SELECT carrier_code, carrier_name, flights,
       ROUND(100 * late_rate, 1)                                   AS late_arrival_pct,
       ROUND(100 * cancel_rate, 2)                                 AS cancel_rate_pct,
       ROUND(avg_arr_delay, 1)                                     AS avg_arrival_delay_min,
       ROUND(100 * late_aircraft_share, 1)                         AS late_aircraft_share_pct,
       ROUND(100 * carrier_share, 1)                               AS airline_caused_share_pct,
       RANK() OVER (ORDER BY late_rate)                            AS on_time_rank
FROM base ORDER BY on_time_rank;

-- 4. Busiest airports (20,000+ departures): departure delay and taxi-out time
CREATE OR REPLACE TABLE mart_airport AS
SELECT origin AS airport, ANY_VALUE(origin_city) AS city,
       COUNT(*)                                                    AS departures,
       ROUND(100.0 * AVG(dep_delayed_15) FILTER (WHERE cancelled = 0), 1) AS late_departure_pct,
       ROUND(100.0 * AVG(cancelled), 2)                            AS cancel_rate_pct,
       ROUND(AVG(taxi_out_min) FILTER (WHERE cancelled = 0), 1)    AS avg_taxi_out_min,
       ROUND(100.0 * SUM(nas_delay_min) / NULLIF(SUM(total_cause_min), 0), 1) AS airspace_share_pct
FROM v_flights GROUP BY origin
HAVING COUNT(*) >= 20000
ORDER BY late_departure_pct DESC;

-- 5. Delay risk by scheduled departure hour
CREATE OR REPLACE TABLE mart_hourly AS
SELECT sched_dep_hour,
       COUNT(*)                                                    AS flights,
       ROUND(100.0 * AVG(dep_delayed_15) FILTER (WHERE cancelled = 0), 1) AS late_departure_pct
FROM v_flights WHERE sched_dep_hour BETWEEN 5 AND 23
GROUP BY ALL ORDER BY sched_dep_hour;

-- 6. Day of week x hour heatmap
CREATE OR REPLACE TABLE mart_dow_hour AS
SELECT day_of_week, sched_dep_hour,
       COUNT(*) AS flights,
       ROUND(100.0 * AVG(dep_delayed_15) FILTER (WHERE cancelled = 0), 1) AS late_departure_pct
FROM v_flights WHERE sched_dep_hour BETWEEN 5 AND 23
GROUP BY ALL ORDER BY day_of_week, sched_dep_hour;

-- 7. Causes of delay (share of all delay minutes) and of cancellations
CREATE OR REPLACE TABLE mart_causes AS
UNPIVOT (
    SELECT SUM(late_aircraft_delay_min) AS "Late-arriving aircraft",
           SUM(carrier_delay_min)       AS "Airline (crew, maintenance, cleaning)",
           SUM(nas_delay_min)           AS "Air traffic system (NAS)",
           SUM(weather_delay_min)       AS "Extreme weather",
           SUM(security_delay_min)      AS "Security"
    FROM v_flights
) ON COLUMNS(*) INTO NAME cause VALUE delay_minutes;

CREATE OR REPLACE TABLE mart_causes_pct AS
SELECT cause, ROUND(delay_minutes / 60.0) AS delay_hours,
       ROUND(100.0 * delay_minutes / SUM(delay_minutes) OVER (), 1) AS share_pct
FROM mart_causes ORDER BY delay_minutes DESC;

CREATE OR REPLACE TABLE mart_cancel_causes AS
SELECT CASE cancel_code WHEN 'A' THEN 'Airline' WHEN 'B' THEN 'Weather'
                        WHEN 'C' THEN 'Air traffic system (NAS)' WHEN 'D' THEN 'Security' END AS cause,
       COUNT(*) AS cancellations,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM v_flights WHERE cancelled = 1 GROUP BY cancel_code ORDER BY cancellations DESC;

-- 8. Knock-on (propagation) effect: follow each aircraft (tail number) through its day.
--    LAG() looks back at the same plane's previous flight.
CREATE OR REPLACE TABLE mart_knock_on AS
WITH legs AS (
    SELECT *,
           LAG(arr_delay_min) OVER w AS prev_arr_delay,
           LAG(cancelled)     OVER w AS prev_cancelled
    FROM v_flights
    WHERE tail_number IS NOT NULL AND tail_number <> ''
    WINDOW w AS (PARTITION BY tail_number, flight_date ORDER BY sched_dep_hhmm)
)
SELECT CASE WHEN prev_arr_delay IS NULL THEN '1 First flight of the day'
            WHEN prev_arr_delay < 15    THEN '2 Plane arrived on time'
            WHEN prev_arr_delay < 60    THEN '3 Plane arrived 15-59 min late'
            ELSE                             '4 Plane arrived 60+ min late' END AS inbound_status,
       COUNT(*)                                          AS flights,
       ROUND(100.0 * AVG(dep_delayed_15), 1)             AS late_departure_pct,
       ROUND(MEDIAN(dep_delay_min), 0)                   AS median_departure_delay_min
FROM legs
WHERE cancelled = 0 AND COALESCE(prev_cancelled, 0) = 0
GROUP BY 1 ORDER BY 1;

-- 9. Delay builds as the plane flies more legs in a day
CREATE OR REPLACE TABLE mart_leg_of_day AS
WITH legs AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY tail_number, flight_date ORDER BY sched_dep_hhmm) AS leg_no
    FROM v_flights WHERE tail_number IS NOT NULL AND tail_number <> ''
)
SELECT LEAST(leg_no, 7)                                              AS leg_of_day,   -- 7 = 7th or later
       COUNT(*)                                                      AS flights,
       ROUND(100.0 * AVG(dep_delayed_15) FILTER (WHERE cancelled = 0), 1) AS late_departure_pct
FROM legs GROUP BY 1 ORDER BY 1;

-- 10. Least reliable busy routes (3,000+ flights)
CREATE OR REPLACE TABLE mart_routes AS
SELECT origin || '-' || dest AS route, origin, dest,
       ANY_VALUE(origin_city) AS origin_city, ANY_VALUE(dest_city) AS dest_city,
       COUNT(*)                                                      AS flights,
       ROUND(100.0 * AVG(arr_delayed_15) FILTER (WHERE completed = 1), 1) AS late_arrival_pct,
       ROUND(100.0 * AVG(cancelled), 2)                              AS cancel_rate_pct,
       ROUND(AVG(arr_delay_min) FILTER (WHERE completed = 1), 1)     AS avg_arrival_delay_min
FROM v_flights GROUP BY origin, dest
HAVING COUNT(*) >= 3000
ORDER BY late_arrival_pct DESC;

-- 12. Morning vs evening reliability by airline (shows how delays pile up through the day)
CREATE OR REPLACE TABLE mart_carrier_time_of_day AS
SELECT carrier_code, carrier_name,
       ROUND(100.0 * AVG(arr_delayed_15) FILTER (WHERE completed = 1 AND sched_dep_hour BETWEEN 5 AND 8), 1)  AS late_pct_dep_before_9am,
       ROUND(100.0 * AVG(arr_delayed_15) FILTER (WHERE completed = 1 AND sched_dep_hour BETWEEN 17 AND 21), 1) AS late_pct_dep_5_to_10pm
FROM v_flights
WHERE carrier_code IN (SELECT carrier_code FROM mart_carrier)
GROUP BY ALL ORDER BY late_pct_dep_5_to_10pm DESC;

-- 11. Tableau extract: one row per month x airline x origin airport x departure time band
CREATE OR REPLACE TABLE tableau_extract AS
SELECT CAST(DATE_TRUNC('month', flight_date) AS DATE) AS month_start, carrier_code, carrier_name, origin AS origin_airport, origin_city, origin_state, dep_time_band,
       COUNT(*)                         AS scheduled_flights,
       SUM(cancelled)                   AS cancelled_flights,
       SUM(completed)                   AS completed_flights,
       COALESCE(SUM(arr_delayed_15) FILTER (WHERE completed = 1), 0) AS late_arrivals,
       COALESCE(SUM(dep_delayed_15) FILTER (WHERE cancelled = 0), 0) AS late_departures,
       COALESCE(ROUND(SUM(arr_delay_min) FILTER (WHERE completed = 1), 0), 0) AS total_arrival_delay_min,
       ROUND(SUM(carrier_delay_min), 0)        AS airline_delay_min,
       ROUND(SUM(weather_delay_min), 0)        AS weather_delay_min,
       ROUND(SUM(nas_delay_min), 0)            AS nas_delay_min,
       ROUND(SUM(security_delay_min), 0)       AS security_delay_min,
       ROUND(SUM(late_aircraft_delay_min), 0)  AS late_aircraft_delay_min
FROM v_flights GROUP BY ALL;
