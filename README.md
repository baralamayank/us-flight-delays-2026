# ✈️ US Flight Delays 2026: Where, When and Why Flights Run Late

**An end-to-end operations analytics project on 3.65 million US domestic flights (May to October 2026)**, built with **SQL (DuckDB), Python (pandas, Matplotlib), Tableau and Excel**.

![Headline KPIs](charts/00_kpis.png)

## Interactive Tableau dashboard

![US Flight Delays Tableau dashboard](dashboard/dashboard.png)

One-page operations dashboard with KPI cards, an airport map, an airline scorecard, time-of-day, monthly trend and delay-cause views, filterable by airline, month and state. Download [`dashboard/US_Flight_Delays_2026.twbx`](dashboard/US_Flight_Delays_2026.twbx) and open it in Tableau Desktop or Tableau Public to explore it.

---

## Business problem

One in four US domestic flights arrives late. Each delay costs airlines crew overtime, missed connections and rebooking, and costs passengers time.
This project answers the questions an **airline operations or network planning team** would ask:

1. Which airlines, airports, routes and times of day have the worst on-time performance?
2. What causes the delay minutes, and how much of it is a late plane passing its delay down the line?
3. Where should the operation add buffer, spare aircraft or schedule changes to cut delays?

## Tools and why

| Tool | What it does here | Why |
|---|---|---|
| **SQL (DuckDB)** | Loads 1.6 GB of raw CSV, cleans and types it, builds 12 summary tables with CTEs, window functions (`LAG`, `ROW_NUMBER`, `RANK`), `UNPIVOT` and aggregations | SQL is the most-requested skill in analyst job postings |
| **Python (pandas, Matplotlib)** | Runs the pipeline, exports the tables, draws every chart | Second most-requested skill; makes the work reproducible |
| **Tableau** | Interactive dashboard with filters by month, airline and state, plus an airport map | Top BI tool in postings next to Power BI, and it runs on Mac |
| **Excel** | Summary workbook with formatted tables and native charts for non-technical readers | Still asked for in a third to half of analyst postings |
| **Parquet** | Stores the cleaned 3.65M-row table in a compact columnar file | Standard format in modern data stacks |

## Data

- **Source:** US Department of Transportation, Bureau of Transportation Statistics (BTS), *Reporting Carrier On-Time Performance (1987-present)*, downloaded from [transtats.bts.gov](https://www.transtats.bts.gov/Tables.asp?QO_VQ=EFD).
- **Period:** May 1 to October 31, 2026, the six most recent months BTS had published when this was built (December 2026).
- **Scale:** 3,652,974 scheduled flights, 13 airlines, 358 airports, 109 columns per flight in the raw files.
- **Definitions (same as the US DOT):** a flight is *late* when it arrives or departs 15+ minutes after schedule. Delay causes are reported by the airlines in five categories.

## Approach

```
BTS monthly CSVs (6 files, 1.6 GB)
   │  python/download_data.py
   ▼
Staging layer: sql/01_staging.sql ──► stg_flights (28 typed, renamed columns) ──► Parquet
   │  python/load_data.py
   ▼
Mart layer: sql/02_marts.sql ──► 12 summary tables + Tableau extract
   │  python/build_marts.py
   ▼
Outputs: charts/ (Matplotlib)  ·  excel/ (openpyxl)  ·  dashboard/ (Tableau)
```

The most useful analysis follows **each aircraft through its day** by tail number. A SQL window function (`LAG ... OVER (PARTITION BY tail_number, flight_date ORDER BY scheduled departure)`) looks up how the same plane's previous flight arrived, which shows how one delay spreads to the next flight.

## Key findings

### 1. Delays snowball from one flight to the next
When a plane lands 15 to 59 minutes late, its next flight leaves late **71%** of the time; after a 60+ minute delay it is **86%**. After an on-time arrival it is only 16%. Among late departures that were not the plane's first flight of the day, **56%** came straight after a late arrival of the same plane.

![Knock-on effect](charts/01_knock_on_effect.png)

### 2. Late-arriving aircraft are the biggest single cause of delay
**42%** of all delay minutes are a late plane carrying its delay forward, ahead of airline issues such as crew and maintenance (31%), the air traffic system (21%) and extreme weather (6%).

![Delay causes](charts/05_delay_causes.png)

### 3. Delay risk climbs all day
Only **7%** of 5 AM departures leave late, rising to **40%** by 8 PM. The more flights a plane has already flown that day, the likelier it is to be late (12% on its 1st flight, 40% on its 7th or later). Thursday and Sunday evenings are the worst times of the week.

![Delay by hour](charts/02_delay_by_hour.png)
![Day and hour heatmap](charts/03_day_hour_heatmap.png)
![Leg of day](charts/09_leg_of_day.png)

### 4. Airline performance differs a lot, and depends on time of day
Envoy (18.3% late) and Delta (19.0%) arrive late least often; Southwest (29.8%), Frontier (28.1%) and American (27.7%) most often. Southwest is the most punctual airline before 9 AM (9% late) but the least punctual after 5 PM (47%), a sign that its tight aircraft turns pass delays down the day. PSA (4.5%), Republic (4.0%) and JetBlue (3.6%) cancel the most flights.

![Airline scorecard](charts/04_airline_scorecard.png)
![Morning vs evening](charts/08_morning_vs_evening.png)

### 5. Problem airports and routes
Dallas Love Field (40% of departures late), Chicago Midway (37%) and Houston Hobby (35%) lead the busy airports, and Southwest runs 93% or more of the flights at each. San Francisco is the problem destination: the five least reliable busy routes all touch SFO (San Diego to SFO arrives late 55% of the time), and **51%** of SFO's arrival delay minutes are blamed on the air traffic system rather than the airlines. JFK has the longest average taxi-out time (29.8 minutes vs 18.9 nationally).

![Worst airports](charts/06_worst_airports.png)

### 6. Summer is the hardest season
July was the worst month (28% late, 2.6% cancelled) and October the best (20% late, 0.5% cancelled). Weather caused **52%** of all cancellations.

![Monthly trend](charts/07_monthly_trend.png)

## Recommendations for an airline operations team

1. **Protect the turn on later flights.** Because a late inbound plane makes the next flight late 71-86% of the time, add 10-15 minutes of ground time to afternoon and evening turns, starting with the 4th flight of a plane's day, where late departures pass 33%.
2. **Break the chain early.** When an inbound plane is 60+ minutes late, swap in a spare aircraft or a different tail at the hub instead of waiting, since waiting leaves the next flight late 86% of the time.
3. **Target evening banks at the worst stations.** Southwest's evening late rate (47%) and its base airports (DAL, MDW, HOU) are where extra buffer or a lighter evening schedule would recover the most flights.
4. **Pad SFO arrivals or shift them off-peak.** Half of SFO's arrival delay is air traffic flow, which the airline can't fix on the day, so realistic block times protect connections and the on-time record.
5. **Plan summer staffing and weather contingency.** July had the most delays and cancellations, and weather drives most cancellations, so spare crews and recovery plans matter most in June to August.

## Repository structure

```
flight-delays/
├── README.md
├── LEARN.md                    step-by-step guide to how the project works
├── requirements.txt
├── run_all.sh                  rebuilds everything from the raw data
├── sql/
│   ├── 01_staging.sql          clean and type the raw flights
│   └── 02_marts.sql            12 business summary tables + Tableau extract
├── python/
│   ├── download_data.py        downloads the six BTS monthly files
│   ├── load_data.py            runs the staging SQL, saves Parquet
│   ├── build_marts.py          runs the mart SQL, exports CSVs
│   ├── make_charts.py          Matplotlib charts for this README
│   └── build_excel.py          Excel summary workbook with charts
├── data/                       summary tables as CSV
├── charts/                     PNG charts
├── excel/flight_delays_summary.xlsx
└── dashboard/
    ├── US_Flight_Delays_2026.twbx  packaged Tableau workbook (data included)
    ├── dashboard.png           dashboard screenshot
    ├── tableau_extract.csv     33,596-row aggregated extract for Tableau
    └── TABLEAU_GUIDE.md        how the dashboard is built
```

## How to run it

```bash
pip install -r requirements.txt
./run_all.sh        # downloads ~180 MB, needs ~2 GB of free disk, runs in a few minutes
```

## Limitations

- BTS covers US airlines' domestic flights only. Spirit reported only 354 flights in this period, so it is left out of the airline rankings (airlines with 10,000+ flights only).
- Delay causes are reported by the airlines themselves and only for flights 15+ minutes late.
- Results describe May to October 2026; winter months behave differently (more de-icing and snow).

## Skills demonstrated

SQL · DuckDB · CTEs · Window functions · Data cleaning · Data modeling (staging and mart layers) · ETL pipeline · Python · pandas · Matplotlib · Data visualization · Tableau · Dashboard design · Excel · KPI reporting · Exploratory data analysis · Root cause analysis · Operations analytics · Parquet · Git and GitHub
