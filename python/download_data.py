"""Step 0: download the raw BTS on-time files (May-Oct 2026) from the official source.

Usage:
    python python/download_data.py raw_data

Each month is a ~30 MB zip with one CSV (~275 MB unzipped, ~600,000 flights).
The raw files are not stored in this repo because of their size.
"""
import sys
import urllib.request
import zipfile
from pathlib import Path

MONTHS = [(2026, m) for m in range(5, 11)]
URL = "https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{y}_{m}.zip"

out = Path(sys.argv[1] if len(sys.argv) > 1 else "raw_data")
out.mkdir(parents=True, exist_ok=True)
for y, m in MONTHS:
    zpath = out / f"{y}_{m:02d}.zip"
    if not zpath.exists():
        print("downloading", y, m)
        urllib.request.urlretrieve(URL.format(y=y, m=m), zpath)
    with zipfile.ZipFile(zpath) as z:
        for name in z.namelist():
            if name.endswith(".csv"):
                target = out / f"ontime_{y}_{m:02d}.csv"
                with z.open(name) as src, open(target, "wb") as dst:
                    dst.write(src.read())
                print("unzipped", target.name)
