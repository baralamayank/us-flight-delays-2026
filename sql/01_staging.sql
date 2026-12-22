-- 01_staging.sql
-- Layer 1 (staging): load the raw BTS monthly CSVs, keep only the columns we need,
-- give them clear names and types. One row = one scheduled domestic flight.
-- {RAW_GLOB} is replaced by the Python runner with the path to the CSV files.

CREATE OR REPLACE TABLE stg_flights AS
SELECT
    CAST(FlightDate AS DATE)                         AS flight_date,
    CAST(Month AS INTEGER)                           AS month,
    CAST(DayOfWeek AS INTEGER)                       AS day_of_week,      -- 1 = Monday ... 7 = Sunday
    Reporting_Airline                                AS carrier_code,
    Tail_Number                                      AS tail_number,
    CAST(Flight_Number_Reporting_Airline AS INTEGER) AS flight_number,
    Origin                                           AS origin,
    OriginCityName                                   AS origin_city,
    OriginState                                      AS origin_state,
    Dest                                             AS dest,
    DestCityName                                     AS dest_city,
    CAST(CRSDepTime AS INTEGER)                      AS sched_dep_hhmm,
    CAST(CRSDepTime AS INTEGER) // 100               AS sched_dep_hour,   -- 0-23
    CAST(DepTime AS INTEGER)                         AS actual_dep_hhmm,
    CAST(DepDelay AS DOUBLE)                         AS dep_delay_min,
    CAST(DepDel15 AS INTEGER)                        AS dep_delayed_15,
    CAST(ArrDelay AS DOUBLE)                         AS arr_delay_min,
    CAST(ArrDel15 AS INTEGER)                        AS arr_delayed_15,   -- BTS definition of "late": 15+ min
    CAST(TaxiOut AS DOUBLE)                          AS taxi_out_min,
    CAST(Cancelled AS INTEGER)                       AS cancelled,
    CancellationCode                                 AS cancel_code,      -- A carrier, B weather, C NAS, D security
    CAST(Diverted AS INTEGER)                        AS diverted,
    CAST(Distance AS DOUBLE)                         AS distance_mi,
    COALESCE(CAST(CarrierDelay AS DOUBLE), 0)        AS carrier_delay_min,
    COALESCE(CAST(WeatherDelay AS DOUBLE), 0)        AS weather_delay_min,
    COALESCE(CAST(NASDelay AS DOUBLE), 0)            AS nas_delay_min,
    COALESCE(CAST(SecurityDelay AS DOUBLE), 0)       AS security_delay_min,
    COALESCE(CAST(LateAircraftDelay AS DOUBLE), 0)   AS late_aircraft_delay_min
FROM read_csv('{RAW_GLOB}', header = true, all_varchar = true, union_by_name = true);
