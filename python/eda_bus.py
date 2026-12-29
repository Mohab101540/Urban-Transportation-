"""Explore bus demand (Q1, Q2) and describe bus speeds.

Reads data/processed/ and writes tables and charts to outputs/eda/.
Subway demand is added separately from the S4 cleaning.
Usage: python python/eda_bus.py
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from common import OUTPUTS, PROCESSED, WEEKDAYS

OUT = OUTPUTS / "eda"
INK, SOFT, GRID = "#191919", "#666666", "#e7e7e7"
BLUES = LinearSegmentedColormap.from_list("blues", ["#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
SERIES = {"Local": "#257de0", "SBS": "#f47230", "Express": "#00b894"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "text.color": INK,
    "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
    "axes.edgecolor": "#c2c2c2", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True, "figure.dpi": 150})


def finish(figure, axis, title, subtitle, name):
    """Add the title and subtitle to a chart, save it and close it."""
    axis.set_title(f"{title}\n", loc="left", fontsize=13, fontweight="bold", color=INK)
    axis.text(0, 1.03, subtitle, transform=axis.transAxes, color=SOFT)
    figure.savefig(OUT / f"{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(figure)


def load_rides():
    """Bus riders of the whole city for each date and hour, with the calendar columns."""
    rides = pd.read_parquet(PROCESSED / "bus_ridership.parquet",
                            columns=["date_key", "hour", "ridership"])
    calendar = pd.read_parquet(PROCESSED / "calendar.parquet")
    hourly = rides.groupby(["date_key", "hour"], as_index=False).ridership.sum()
    return hourly.merge(calendar, on="date_key", validate="many_to_one")


def demand_by_hour(hourly, results):
    """Q1: average riders for each hour and day of week, holidays excluded."""
    normal = hourly[~hourly.is_federal_holiday]
    grid = normal.pivot_table(index="day_of_week", columns="hour", values="ridership",
                              aggfunc="mean").reindex(WEEKDAYS)
    grid.round(0).to_csv(OUT / "bus_hour_by_day.csv")
    figure, axis = plt.subplots(figsize=(10, 3.6))
    image = axis.imshow(grid / 1000, aspect="auto", cmap=BLUES, vmin=0)
    axis.set_xticks(range(24), [f"{h:02d}" for h in range(24)])
    axis.set_yticks(range(7), WEEKDAYS)
    axis.set_xticks([x - 0.5 for x in range(1, 24)], minor=True)
    axis.set_yticks([y - 0.5 for y in range(1, 7)], minor=True)
    axis.grid(False)
    axis.grid(which="minor", color="white", linewidth=1.5)
    axis.tick_params(which="both", length=0)
    axis.spines[:].set_visible(False)
    axis.set_xlabel("Hour starting")
    bar = figure.colorbar(image, ax=axis, pad=0.02)
    bar.outline.set_visible(False)
    bar.set_label("Thousand riders per hour", color=SOFT)
    finish(figure, axis, "Weekday bus demand has a sharp morning peak and a long afternoon one",
           "Average NYC bus riders by hour and day, 2023, federal holidays excluded",
           "bus_hour_by_day")

    weekday = normal[~normal.is_weekend].groupby("hour").ridership.sum()
    share = (weekday / weekday.sum()).rename("share_of_weekday_riders")
    table = share.to_frame().assign(times_even_share=share * 24)
    table["is_peak"] = table.times_even_share >= 1.5
    table.round(4).to_csv(OUT / "bus_hourly_share.csv")
    results["peak_hours"] = [int(h) for h in table.index[table.is_peak]]
    results["share_of_weekday_riders_in_peak_hours"] = float(share[table.is_peak].sum())
    busiest = grid.stack().idxmax()
    results["busiest_slot"] = {"day": busiest[0], "hour": int(busiest[1]),
                               "average_riders": float(grid.stack().max())}


def demand_by_month(hourly, results):
    """Q2: average daily riders per month, on ordinary weekdays and weekends."""
    daily = hourly.groupby(["date", "month", "day_of_week", "day_type"],
                           as_index=False).ridership.sum()
    monthly = daily.pivot_table(index="month", columns="day_type", values="ridership",
                                aggfunc="mean")[["Weekday", "Weekend"]]
    monthly.round(0).to_csv(OUT / "bus_month_by_day_type.csv")
    figure, axis = plt.subplots(figsize=(9, 4))
    for name, color in (("Weekday", SERIES["Local"]), ("Weekend", SERIES["SBS"])):
        axis.plot(MONTHS, monthly[name] / 1e6, color=color, linewidth=2, marker="o",
                  markersize=6, markeredgecolor="white")
        axis.annotate(name, (11, monthly[name].iloc[-1] / 1e6), xytext=(10, 0),
                      textcoords="offset points", va="center", color=INK)
    axis.set_ylim(0)
    axis.grid(axis="x", visible=False)
    axis.set_ylabel("Million riders per day")
    finish(figure, axis, "Weekday bus demand falls in summer and again in December",
           "Average NYC bus riders per day, 2023, federal holidays excluded",
           "bus_month_by_day_type")
    results["weekday_riders_per_day"] = {m: round(v) for m, v in
                                         zip(MONTHS, monthly.Weekday)}
    results["average_riders_per_day"] = {k: round(v) for k, v in
                                         daily.groupby("day_type").ridership.mean().items()}

    # Days far from the usual level for that day of the week. They stay in the data.
    daily["ratio_to_usual"] = daily.ridership / daily.groupby(
        "day_of_week").ridership.transform("median")
    unusual = daily[(daily.ratio_to_usual < 0.75) | (daily.ratio_to_usual > 1.25)]
    unusual.sort_values("ratio_to_usual").round({"ratio_to_usual": 3}).to_csv(OUT / "bus_unusual_days.csv",
                                                          index=False)
    results["unusual_days"] = len(unusual)
    results["unusual_days_that_are_holidays"] = int((unusual.day_type == "Holiday").sum())


def speed_by_hour(results):
    """Calculate and draw weekday speed by hour, and test the effect of the outliers."""
    segments = pd.read_parquet(PROCESSED / "bus_segments.parquet",
                               columns=["segment_id", "route_type"])
    speeds = pd.read_parquet(PROCESSED / "bus_segment_speeds.parquet",
                             columns=["segment_id", "day_number", "hour", "total_miles",
                                      "total_minutes", "is_outlier"])
    speeds = speeds[speeds.day_number <= 5].merge(segments, on="segment_id")

    def average(frame):
        """Total distance divided by total time for each route type and hour."""
        total = frame.groupby(["route_type", "hour"])[["total_miles", "total_minutes"]].sum()
        return (total.total_miles / (total.total_minutes / 60)).unstack(0)

    table = average(speeds)
    table.round(2).to_csv(OUT / "bus_speed_by_hour.csv")
    without = average(speeds[~speeds.is_outlier])
    results["largest_mph_change_if_outliers_removed"] = float(
        (table - without)[list(SERIES)].abs().max().max())
    figure, axis = plt.subplots(figsize=(9, 4))
    for name, color in SERIES.items():
        axis.plot(table.index, table[name], color=color, linewidth=2, label=name)
    axis.set_ylim(0)
    axis.set_xlim(0, 23)
    axis.set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    axis.grid(axis="x", visible=False)
    axis.set_ylabel("Miles per hour")
    axis.legend(frameon=False, ncols=3, loc="lower left", labelcolor=INK)
    finish(figure, axis, "Local buses are slowest in mid-afternoon, not in the morning peak",
           "Average weekday speed by hour and route type, 2023", "bus_speed_by_hour")
    results["weekday_speed_mph"] = {
        name: {"slowest_hour": int(table[name].idxmin()), "slowest": float(table[name].min()),
               "fastest_hour": int(table[name].idxmax()), "fastest": float(table[name].max())}
        for name in SERIES}


def compare_outlier_rules(results):
    """Compare our rule with the z-score and IQR rules taught in lecture 8."""
    speeds = pd.read_parquet(PROCESSED / "bus_segment_speeds.parquet",
                             columns=["segment_id", "speed_mph", "is_outlier"])
    mph = speeds.speed_mph
    q1, q3 = mph.quantile([0.25, 0.75])
    rules = {
        "z_score_3": (mph - mph.mean()).abs() > 3 * mph.std(),
        "iqr_1.5": (mph < q1 - 1.5 * (q3 - q1)) | (mph > q3 + 1.5 * (q3 - q1)),
        "iqr_3": (mph < q1 - 3 * (q3 - q1)) | (mph > q3 + 3 * (q3 - q1)),
        "ours_3x_segment_median": speeds.is_outlier,
    }
    # A segment whose own median is flagged is a fast road, not a data error.
    usual = speeds.groupby("segment_id").speed_mph.transform("median")
    fast_road = usual > q3 + 1.5 * (q3 - q1)
    results["outlier_rules"] = {
        name: {"rows": int(flag.sum()), "share": round(float(flag.mean()), 5),
               "share_on_normally_fast_segments": round(float(fast_road[flag].mean()), 3),
               "slow_outliers": int((flag & (mph < mph.median())).sum())}
        for name, flag in rules.items()}

def summary_statistics():
    """Save summary statistics of riders per route for each route type."""
    routes = pd.read_parquet(PROCESSED / "bus_routes.parquet")
    share = pd.read_parquet(PROCESSED / "bus_hourly_share.parquet",
                            columns=["route_id", "weekday_riders_per_day"])
    merged = routes.merge(share, on="route_id")
    merged.groupby("primary_route_type").weekday_riders_per_day.describe().round(1).to_csv(
        OUT / "bus_route_statistics.csv")


def main():
    """Run every bus analysis and save the results."""
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    hourly = load_rides()
    demand_by_hour(hourly, results)
    demand_by_month(hourly, results)
    speed_by_hour(results)
    compare_outlier_rules(results)
    summary_statistics()
    (OUT / "bus_results.json").write_text(json.dumps(results, indent=2), "utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
