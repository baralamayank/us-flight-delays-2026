# How this project works, step by step

This guide explains each step in plain words, so you can rebuild it, change it and explain it in an interview.

## Step 0. Get the data (`python/download_data.py`)
The US Department of Transportation publishes every domestic flight by the big US airlines, one file per month.
Each row is one flight: date, airline, plane's tail number, origin, destination, scheduled and actual times,
minutes late, whether it was cancelled, and how many delay minutes the airline blames on each cause.
The script downloads May to October 2026 (6 files, about 600,000 flights each).

## Step 1. Staging layer (`sql/01_staging.sql`, run by `python/load_data.py`)
Raw data is messy: 109 columns, everything read as text, cryptic names like `CRSDepTime`.
The staging query:
- keeps the 28 columns we need,
- converts text to the right types (`CAST(... AS DATE)`, `AS INTEGER`, `AS DOUBLE`),
- renames columns to clear names (`CRSDepTime` becomes `sched_dep_hhmm`),
- turns blank delay-cause minutes into 0 with `COALESCE`,
- derives the scheduled departure hour with integer division (`1745 // 100 = 17`).

**Why DuckDB?** It is a SQL database that runs inside Python with no server to install. It handles
1.6 GB of CSV comfortably on a laptop. The SQL you write is standard, so it carries over to
Snowflake, BigQuery, PostgreSQL or SQL Server at work.

The clean table is saved as **Parquet**, a compressed column-based file format that is much smaller
and faster than CSV.

## Step 2. Mart layer (`sql/02_marts.sql`, run by `python/build_marts.py`)
"Marts" are summary tables built for one business question each. Splitting the work into a
**staging** layer and a **mart** layer is how analytics teams organize SQL (tools like dbt use the same idea).

SQL techniques used, with where to find them:
| Technique | Where | What it does |
|---|---|---|
| `GROUP BY` + `COUNT`, `AVG`, `SUM` | every mart | totals and rates per airline, airport, hour |
| `FILTER (WHERE ...)` | `mart_carrier` | averages only over completed flights, in one pass |
| `HAVING` | `mart_airport`, `mart_routes` | keeps only busy airports and routes, so small samples don't top the list |
| CTE (`WITH ... AS`) | `mart_carrier`, `mart_knock_on` | breaks a query into readable steps |
| `LAG()` window function | `mart_knock_on` | looks up the same plane's previous flight |
| `ROW_NUMBER()` window function | `mart_leg_of_day` | numbers each plane's flights through the day |
| `RANK()` window function | `mart_carrier` | ranks airlines by on-time rate |
| `SUM(...) OVER ()` | `mart_causes_pct` | share of total without a second query |
| `UNPIVOT` | `mart_causes` | turns five cause columns into rows for charting |
| `LEFT JOIN` to a lookup table | `v_flights` | adds airline names to two-letter codes |
| `CASE WHEN` | `v_flights`, `mart_knock_on` | groups hours into time bands and inbound delay into buckets |

**The key idea (knock-on delays):** a plane flies several flights a day. If flight 1 lands late,
flight 2 usually leaves late. `PARTITION BY tail_number, flight_date ORDER BY sched_dep_hhmm` puts each
plane's flights for each day in order, and `LAG(arr_delay_min)` reads the previous flight's arrival delay.

## Step 3. Charts (`python/make_charts.py`)
pandas reads each summary CSV and Matplotlib draws a chart. Every chart has a title that states
the finding (not just "Delays by hour"), a subtitle saying what is measured, and the data source.
One color is used for a single series, so the colors never mean something they don't.

## Step 4. Excel workbook (`python/build_excel.py`)
`openpyxl` writes each summary table to its own sheet as a formatted Excel table (filter and sort
buttons included) and adds native Excel bar and line charts. Managers who don't use Python or
Tableau can open it directly.

## Step 5. Tableau dashboard (`dashboard/`)
`tableau_extract.csv` is pre-aggregated to 33,596 rows (month x airline x airport x time band) so
Tableau stays fast. Follow `dashboard/TABLEAU_GUIDE.md` to build and publish the dashboard.

## Try it yourself (good practice questions)
1. Change the late threshold from 15 to 30 minutes. Which airline ranking changes?
2. Add a mart for destination airports instead of origin airports.
3. Which tail numbers flew the most flights per day, and are those planes later than average?
4. Add November 2026 when BTS publishes it and re-run `run_all.sh`.
