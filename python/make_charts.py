"""Step 3: turn the summary CSVs into README charts (PNG) in charts/.

Usage:
    python python/make_charts.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data", ROOT / "charts"
OUT.mkdir(exist_ok=True)

# Palette (colorblind-checked): one blue for single series, orange for a second series,
# gray for context, an ordered blue ramp for ordered categories.
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#c4c4c4"
RAMP = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SOURCE = "Source: US DOT / BTS Reporting Carrier On-Time Performance, May-Oct 2026 (3.65M domestic flights)"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlesize": 13,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 26,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": False, "figure.dpi": 100,
})


def finish(fig, ax, name, subtitle, grid_axis="y"):
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, color=INK2, fontsize=10, va="bottom")
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    fig.text(0.01, 0.01, SOURCE, color=INK2, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)
    print("saved", name)


def pct_axis(ax, axis="y"):
    fmt = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


# 0. KPI banner
k = pd.read_csv(DATA / "kpis.csv").iloc[0]
fig = plt.figure(figsize=(10, 2.2))
tiles = [
    (f"{k.scheduled_flights / 1e6:.2f}M", "domestic flights\nanalyzed"),
    (f"{k.on_time_arrival_pct:.1f}%", "arrived on time\n(within 15 minutes)"),
    (f"{k.cancel_rate_pct:.2f}%", "of scheduled flights\ncancelled"),
    (f"{k.total_delay_hours / 1e6:.2f}M", "hours of delay\ntraced to a cause"),
]
for i, (big, small) in enumerate(tiles):
    x = 0.125 + i * 0.25
    fig.text(x, 0.68, big, ha="center", va="center", fontsize=26, fontweight="bold", color=BLUE)
    fig.text(x, 0.32, small, ha="center", va="center", fontsize=10, color=INK2, linespacing=1.3)
fig.text(0.01, 0.03, SOURCE, color=INK2, fontsize=7.5)
fig.savefig(OUT / "00_kpis.png", dpi=200, facecolor="white")
plt.close(fig)
print("saved 00_kpis.png")

# 1. Knock-on effect
d = pd.read_csv(DATA / "knock_on.csv")
d["label"] = d.inbound_status.str[2:].str.replace("Plane arrived ", "Inbound plane\n", regex=False) \
    .str.replace("First flight of the day", "First flight\nof the day", regex=False)
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.bar(d.label, d.late_departure_pct, color=RAMP, width=0.6)
for b, v in zip(bars, d.late_departure_pct):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}%", ha="center", fontsize=11, fontweight="bold")
ax.set_ylim(0, 100); pct_axis(ax)
ax.set_ylabel("Next flight departs 15+ min late")
ax.set_title("One late plane makes the next flight late 71-86% of the time")
finish(fig, ax, "01_knock_on_effect.png", "Share of flights that depart late, by how the same aircraft's previous flight arrived")

# 2. Delay risk by hour
d = pd.read_csv(DATA / "hourly.csv")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(d.sched_dep_hour, d.late_departure_pct, color=BLUE, linewidth=2, marker="o", markersize=5)
lo, hi = d.loc[d.late_departure_pct.idxmin()], d.loc[d.late_departure_pct.idxmax()]
for row, off in ((lo, -6), (hi, 4)):
    ax.annotate(f"{row.late_departure_pct:.0f}% at {int(row.sched_dep_hour)}:00", (row.sched_dep_hour, row.late_departure_pct),
                xytext=(0, off * 3), textcoords="offset points", ha="center", fontsize=10, fontweight="bold")
ax.set_xticks(range(5, 24, 2)); ax.set_xticklabels([f"{h}:00" for h in range(5, 24, 2)])
ax.set_ylim(0, 50); pct_axis(ax)
ax.set_xlabel("Scheduled departure hour (local time)"); ax.set_ylabel("Departs 15+ min late")
ax.set_title("Delay risk climbs all day: 7% at dawn, 40% by evening")
finish(fig, ax, "02_delay_by_hour.png", "Share of departures that leave 15+ minutes late, by scheduled hour")

# 3. Day x hour heatmap
d = pd.read_csv(DATA / "dow_hour.csv").pivot(index="day_of_week", columns="sched_dep_hour", values="late_departure_pct")
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blues", ["#eef5fe", "#84b9f3", "#257de0", "#0e3d7e"])
fig, ax = plt.subplots(figsize=(9, 3.8))
im = ax.imshow(d.values, cmap=cmap, aspect="auto", vmin=0, vmax=50)
ax.set_yticks(range(7)); ax.set_yticklabels(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
ax.set_xticks(range(0, d.shape[1], 2)); ax.set_xticklabels([f"{h}:00" for h in d.columns[::2]])
ax.set_xlabel("Scheduled departure hour (local time)")
cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02); cb.outline.set_visible(False)
cb.ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
for s in ax.spines.values():
    s.set_visible(False)
ax.set_title("Thursday and Sunday evenings are the riskiest times to fly")
finish(fig, ax, "03_day_hour_heatmap.png", "Share of departures leaving 15+ minutes late, by weekday and scheduled hour", grid_axis=None)

# 4. Airline scorecard
d = pd.read_csv(DATA / "carrier.csv").sort_values("late_arrival_pct")
avg = 100 - k.on_time_arrival_pct
fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(d.carrier_name, d.late_arrival_pct, color=BLUE, height=0.6)
for y, (v, c) in enumerate(zip(d.late_arrival_pct, d.cancel_rate_pct)):
    ax.text(v + 0.5, y, f"{v:.1f}%", va="center", fontsize=9)
ax.axvline(avg, color=INK2, linewidth=1)
ax.text(avg + 0.3, len(d) - 0.4, f"All airlines {avg:.1f}%", color=INK2, fontsize=9, va="bottom")
ax.invert_yaxis(); ax.set_xlim(0, 35); pct_axis(ax, "x")
ax.set_xlabel("Arrived 15+ min late (completed flights)")
ax.set_title("Envoy and Delta arrive late least; Southwest most")
finish(fig, ax, "04_airline_scorecard.png", "Late-arrival rate by operating airline (airlines with 10,000+ flights)", grid_axis="x")

# 5. Causes
d = pd.read_csv(DATA / "causes_pct.csv").sort_values("share_pct")
colors = [BLUE if c.startswith("Late-arriving") else GRAY for c in d.cause]
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(d.cause, d.share_pct, color=colors, height=0.6)
for y, v in enumerate(d.share_pct):
    ax.text(v + 0.6, y, f"{v:.1f}%", va="center", fontsize=10)
ax.set_xlim(0, 50); pct_axis(ax, "x")
ax.set_xlabel("Share of all delay minutes")
ax.set_title("42% of delay minutes come from a plane that arrived late")
finish(fig, ax, "05_delay_causes.png", "Delay minutes by cause, as reported by airlines to the US DOT", grid_axis="x")

# 6. Airports
d = pd.read_csv(DATA / "airport.csv").head(12).iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(d.airport + " " + d.city.str.split(",").str[0], d.late_departure_pct, color=BLUE, height=0.6)
for y, v in enumerate(d.late_departure_pct):
    ax.text(v + 0.4, y, f"{v:.1f}%", va="center", fontsize=9)
all_dep = pd.read_csv(DATA / "hourly.csv")
nat = (all_dep.late_departure_pct * all_dep.flights).sum() / all_dep.flights.sum()
ax.axvline(nat, color=INK2, linewidth=1)
ax.text(nat + 0.3, -0.9, f"All airports {nat:.0f}%", color=INK2, fontsize=9)
ax.set_xlim(0, 45); pct_axis(ax, "x"); ax.set_ylim(-1.2, len(d) - 0.4)
ax.set_xlabel("Departed 15+ min late")
ax.set_title("Southwest's busiest bases lead late departures")
finish(fig, ax, "06_worst_airports.png", "Airports with 20,000+ departures; DAL, MDW and HOU are 93%+ Southwest", grid_axis="x")

# 7. Monthly trend (two panels, one axis each)
d = pd.read_csv(DATA / "monthly.csv")
months = ["May", "Jun", "Jul", "Aug", "Sep", "Oct"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.8))
for ax, col, title, top in ((a1, "late_arrival_pct", "Late arrivals", 35), (a2, "cancel_rate_pct", "Cancellations", 3.5)):
    ax.plot(months, d[col], color=BLUE, linewidth=2, marker="o", markersize=5)
    i = d[col].idxmax()
    ax.annotate(f"{d[col][i]:.1f}%", (months[i], d[col][i]), xytext=(0, 8), textcoords="offset points", ha="center", fontweight="bold")
    ax.set_ylim(0, top); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}%"))
    ax.set_title(title, fontsize=11, pad=8); ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
fig.suptitle("July was the worst month for both delays and cancellations", x=0.01, ha="left", fontweight="bold", fontsize=13)
fig.text(0.01, 0.01, SOURCE, color=INK2, fontsize=7.5)
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
fig.savefig(OUT / "07_monthly_trend.png", dpi=200, facecolor="white"); plt.close(fig)
print("saved 07_monthly_trend.png")

# 8. Morning vs evening by airline (two series)
d = pd.read_csv(DATA / "carrier_time_of_day.csv").iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 5.2))
y = range(len(d))
ax.barh([i + 0.18 for i in y], d.late_pct_dep_before_9am, height=0.34, color=BLUE, label="Departs 5-9 AM")
ax.barh([i - 0.18 for i in y], d.late_pct_dep_5_to_10pm, height=0.34, color=ORANGE, label="Departs 5-10 PM")
for i, v in zip(y, d.late_pct_dep_5_to_10pm):
    ax.text(v + 0.5, i - 0.18, f"{v:.0f}%", va="center", fontsize=8.5)
for i, v in zip(y, d.late_pct_dep_before_9am):
    ax.text(v + 0.5, i + 0.18, f"{v:.0f}%", va="center", fontsize=8.5)
ax.set_yticks(list(y)); ax.set_yticklabels(d.carrier_name)
ax.set_xlim(0, 55); pct_axis(ax, "x"); ax.set_xlabel("Arrived 15+ min late")
ax.legend(frameon=False, loc="lower right")
ax.set_title("Southwest: most punctual at dawn, least by evening")
finish(fig, ax, "08_morning_vs_evening.png", "Late-arrival rate for morning vs evening departures, by airline", grid_axis="x")

# 9. Leg of day
d = pd.read_csv(DATA / "leg_of_day.csv")
labels = [f"{n}{'st' if n == 1 else 'nd' if n == 2 else 'rd' if n == 3 else 'th'}" for n in d.leg_of_day]
labels[-1] = "7th+"
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.bar(labels, d.late_departure_pct, color=BLUE, width=0.6)
for i, v in enumerate(d.late_departure_pct):
    ax.text(i, v + 1, f"{v:.0f}%", ha="center", fontsize=10)
ax.set_ylim(0, 50); pct_axis(ax)
ax.set_xlabel("The aircraft's nth flight of the day"); ax.set_ylabel("Departs 15+ min late")
ax.set_title("Each extra flight in a plane's day adds delay risk")
finish(fig, ax, "09_leg_of_day.png", "Late-departure rate by how many flights the same aircraft has already flown that day")
