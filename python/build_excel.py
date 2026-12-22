"""Step 4: build an Excel summary workbook (excel/flight_delays_summary.xlsx).

Usage:
    python python/build_excel.py

One sheet per summary table, formatted as Excel tables, plus native Excel bar charts,
so a manager can filter and sort without Python.
"""
import re
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "excel" / "flight_delays_summary.xlsx"
OUT.parent.mkdir(exist_ok=True)

HEADER_FILL = PatternFill("solid", fgColor="257DE0")
TITLE = Font(bold=True, size=14)


def add_sheet(wb, name, df, headers, note):
    ws = wb.create_sheet(name)
    ws["A1"] = note
    ws["A1"].font = Font(italic=True, color="666666")
    df = df.copy()
    df.columns = headers
    start = 3
    for j, h in enumerate(headers, 1):
        c = ws.cell(row=start, column=j, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HEADER_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for i, row in enumerate(df.itertuples(index=False), start + 1):
        for j, v in enumerate(row, 1):
            ws.cell(row=i, column=j, value=v.item() if hasattr(v, "item") else v)
    last = start + len(df)
    ref = f"A{start}:{get_column_letter(len(headers))}{last}"
    tbl = Table(displayName="tbl_" + re.sub(r"[^A-Za-z0-9]", "_", name), ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(tbl)
    for j, h in enumerate(headers, 1):
        width = max(len(str(h)), *(len(f"{v:,}" if isinstance(v, (int, float)) else str(v)) for v in df.iloc[:, j - 1]))
        ws.column_dimensions[get_column_letter(j)].width = min(max(width + 2, 10), 40)
        if df.iloc[:, j - 1].dtype.kind in "iu":
            for r in range(start + 1, last + 1):
                ws.cell(row=r, column=j).number_format = "#,##0"
    ws.row_dimensions[start].height = 32
    ws.freeze_panes = ws.cell(row=start + 1, column=1)
    return ws, start, last


def bar_chart(ws, title, cat_col, val_col, start, last, anchor, horizontal=True, y_title=""):
    ch = BarChart()
    ch.type = "bar" if horizontal else "col"
    ch.title, ch.style, ch.legend = title, 10, None
    ch.y_axis.title = y_title
    ch.add_data(Reference(ws, min_col=val_col, min_row=start, max_row=last), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=cat_col, min_row=start + 1, max_row=last))
    ch.height, ch.width = 9, 16
    if horizontal:
        ch.x_axis.scaling.orientation = "maxMin"
    ch.series[0].graphicalProperties.solidFill = "257DE0"
    ws.add_chart(ch, anchor)


wb = Workbook()
ws = wb.active
ws.title = "Summary"
k = pd.read_csv(DATA / "kpis.csv").iloc[0]
ws["A1"] = "US Flight Delays, May to October 2026"
ws["A1"].font = TITLE
ws["A2"] = "Source: US DOT Bureau of Transportation Statistics, Reporting Carrier On-Time Performance"
ws["A2"].font = Font(italic=True, color="666666")
rows = [
    ("Scheduled domestic flights", int(k.scheduled_flights), "#,##0"),
    ("Cancelled flights", int(k.cancelled_flights), "#,##0"),
    ("Cancellation rate (%)", float(k.cancel_rate_pct), "0.00"),
    ("On-time arrival rate (%)", float(k.on_time_arrival_pct), "0.0"),
    ("Average minutes late, when late", float(k.avg_minutes_late_when_late), "0.0"),
    ("Total delay hours (with a reported cause)", int(k.total_delay_hours), "#,##0"),
    ("Airlines", int(k.airlines), "0"),
    ("Airports", int(k.airports), "0"),
]
for i, (label, val, fmt) in enumerate(rows, 4):
    ws.cell(row=i, column=1, value=label).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=val)
    c.number_format = fmt
findings = [
    "1. Delays snowball: when a plane lands 15-59 min late, its next flight leaves late 71% of the time (86% after a 60+ min delay), vs 16% after an on-time arrival.",
    "2. Late-arriving aircraft cause 42% of all delay minutes, more than airline issues (31%), air traffic system (21%) or weather (6%).",
    "3. Delay risk rises through the day, from 7% of 5 AM departures to 40% at 8 PM. Thursday and Sunday evenings are the worst.",
    "4. Southwest is the most punctual airline before 9 AM (9% late) but the least punctual after 5 PM (47% late).",
    "5. Weather caused 52% of cancellations. July was the worst month (28% late, 2.6% cancelled).",
]
ws["A14"] = "Key findings"
ws["A14"].font = Font(bold=True, size=12)
for i, f in enumerate(findings, 15):
    ws.cell(row=i, column=1, value=f)
ws.column_dimensions["A"].width = 44
ws.column_dimensions["B"].width = 14

d = pd.read_csv(DATA / "carrier.csv")
s, a, b = add_sheet(wb, "Airlines", d, ["Code", "Airline", "Scheduled flights", "Late arrivals (%)", "Cancelled (%)",
                                        "Avg arrival delay (min)", "Delay from late aircraft (%)", "Delay caused by airline (%)", "On-time rank"],
                    "Airlines with 10,000+ scheduled flights, May-Oct 2026. Late = arrived 15+ minutes after schedule.")
bar_chart(s, "Late arrivals (%) by airline", 2, 4, a, b, "K3")

d = pd.read_csv(DATA / "carrier_time_of_day.csv")
s, a, b = add_sheet(wb, "Airlines by time", d, ["Code", "Airline", "Late (%) departing 5-9 AM", "Late (%) departing 5-10 PM"],
                    "Late-arrival rate for morning vs evening departures.")
ch = BarChart(); ch.type = "bar"; ch.title = "Morning vs evening late arrivals (%)"; ch.style = 10
ch.add_data(Reference(s, min_col=3, max_col=4, min_row=a, max_row=b), titles_from_data=True)
ch.set_categories(Reference(s, min_col=2, min_row=a + 1, max_row=b)); ch.height, ch.width = 10, 16
ch.x_axis.scaling.orientation = "maxMin"
ch.series[0].graphicalProperties.solidFill = "257DE0"; ch.series[1].graphicalProperties.solidFill = "F47230"
s.add_chart(ch, "G3")

d = pd.read_csv(DATA / "airport.csv")
add_sheet(wb, "Airports", d, ["Airport", "City", "Departures", "Late departures (%)", "Cancelled (%)", "Avg taxi-out (min)",
                              "Delay from air traffic system (%)"],
          "Airports with 20,000+ departures, ranked by late-departure rate.")

d = pd.read_csv(DATA / "routes.csv")
add_sheet(wb, "Routes", d, ["Route", "Origin", "Destination", "Origin city", "Destination city", "Flights",
                            "Late arrivals (%)", "Cancelled (%)", "Avg arrival delay (min)"],
          "Routes with 3,000+ flights, least reliable first.")

d = pd.read_csv(DATA / "hourly.csv")
s, a, b = add_sheet(wb, "By hour", d, ["Scheduled departure hour", "Flights", "Late departures (%)"],
                    "Late-departure rate by scheduled departure hour (local time).")
bar_chart(s, "Late departures (%) by scheduled hour", 1, 3, a, b, "E3", horizontal=False)

d = pd.read_csv(DATA / "knock_on.csv")
d["inbound_status"] = d.inbound_status.str[2:]
s, a, b = add_sheet(wb, "Knock-on effect", d, ["How the same plane's previous flight arrived", "Flights",
                                               "Next flight departs late (%)", "Median departure delay (min)"],
                    "Built with SQL window functions (LAG) over each aircraft's flights in a day.")
bar_chart(s, "Next flight departs late (%)", 1, 3, a, b, "F3", horizontal=False)

d = pd.read_csv(DATA / "leg_of_day.csv")
add_sheet(wb, "Leg of day", d, ["Aircraft's nth flight of the day (7 = 7th+)", "Flights", "Late departures (%)"],
          "Delay risk by how many flights the plane has already flown that day.")

d = pd.read_csv(DATA / "causes_pct.csv")
s, a, b = add_sheet(wb, "Delay causes", d, ["Cause", "Delay hours", "Share of delay minutes (%)"],
                    "Cause of delay minutes as reported by airlines to the US DOT.")
bar_chart(s, "Share of delay minutes (%)", 1, 3, a, b, "E3")

d = pd.read_csv(DATA / "cancel_causes.csv")
add_sheet(wb, "Cancellation causes", d, ["Cause", "Cancellations", "Share (%)"], "Reported cause of cancelled flights.")

d = pd.read_csv(DATA / "monthly.csv")
d["month"] = d.month.map({5: "May", 6: "Jun", 7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct"})
s, a, b = add_sheet(wb, "Monthly", d, ["Month (2026)", "Flights", "Late arrivals (%)", "Cancelled (%)"], "Monthly trend.")
ch = LineChart(); ch.title = "Late arrivals (%) by month"; ch.style = 10; ch.legend = None
ch.add_data(Reference(s, min_col=3, min_row=a, max_row=b), titles_from_data=True)
ch.set_categories(Reference(s, min_col=1, min_row=a + 1, max_row=b)); ch.height, ch.width = 8, 14
ch.series[0].graphicalProperties.line.solidFill = "257DE0"
s.add_chart(ch, "F3")

wb.save(OUT)
print("saved", OUT)
