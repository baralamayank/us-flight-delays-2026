"""Step 2: build the summary tables (marts) with SQL and export them as CSV.

Usage:
    python python/build_marts.py [folder that holds flights.duckdb]

Runs sql/02_marts.sql inside DuckDB, then writes every mart_* table to data/*.csv
and the Tableau extract to dashboard/tableau_extract.csv.
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
work = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "data"

con = duckdb.connect(str(work / "flights.duckdb"))
con.execute((ROOT / "sql" / "02_marts.sql").read_text())

tables = [r[0] for r in con.execute(
    "SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'mart_%' ORDER BY 1").fetchall()]
for t in tables:
    if t == "mart_causes":
        continue
    out = ROOT / "data" / f"{t.removeprefix('mart_')}.csv"
    con.execute(f"COPY {t} TO '{out}' (HEADER)")
    print(f"wrote {out.name}")

con.execute(f"COPY tableau_extract TO '{ROOT / 'dashboard' / 'tableau_extract.csv'}' (HEADER)")
print("wrote dashboard/tableau_extract.csv")
