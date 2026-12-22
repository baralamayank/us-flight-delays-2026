"""Step 1: load the six monthly BTS CSV files into a DuckDB database.

Usage:
    python python/load_data.py path/to/csv_folder

It runs sql/01_staging.sql and saves the clean table as data/flights_2026_05_10.parquet
(that file is large and is not uploaded to GitHub; run this script to rebuild it).
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
csv_folder = Path(sys.argv[1]).resolve()
work = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else ROOT / "data"
work.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(work / "flights.duckdb"))
sql = (ROOT / "sql" / "01_staging.sql").read_text()
con.execute(sql.replace("{RAW_GLOB}", str(csv_folder / "*.csv")))
con.execute(f"COPY stg_flights TO '{work / 'flights_2026_05_10.parquet'}' (FORMAT parquet)")
print(con.execute("""
    SELECT COUNT(*) AS flights, MIN(flight_date) AS first_day, MAX(flight_date) AS last_day,
           COUNT(DISTINCT carrier_code) AS airlines, COUNT(DISTINCT origin) AS airports
    FROM stg_flights
""").df().to_string(index=False))
