#!/bin/sh
# Rebuild the whole project from scratch (takes a few minutes; needs ~2 GB free disk).
set -e
python3 python/download_data.py raw_data
python3 python/load_data.py raw_data
python3 python/build_marts.py
python3 python/make_charts.py
python3 python/build_excel.py
