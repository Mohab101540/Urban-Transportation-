"""Run sql/q6_q7.sql in the MySQL database, check it with Pandas and describe express load.

Results go to outputs/sql/, and the chart and statistics for Q7 to outputs/eda/.
Needs the database from python/load_database.py.
Usage: python python/run_q6_q7.py
"""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import OUTPUTS, PROCESSED
from eda_bus import BLUES, INK, SOFT, finish
from load_database import connect
from run_q1_q3 import close, connect as connect_files, read_sql, save

OUT, EDA = OUTPUTS / "sql", OUTPUTS / "eda"
MIN_TRIPS = 30
SHOWN = 15


def run_queries():
    """Run the seven queries in MySQL and save the results."""
    results, connection = {}, connect()
    cursor = connection.cursor()
    for name, query in read_sql("q6_q7.sql").items():
        cursor.execute(query)
        frame = pd.DataFrame(cursor.fetchall(), columns=cursor.column_names)
        for column in frame.columns[frame.dtypes == object]:  # MySQL sends decimals as objects
            try:
                frame[column] = pd.to_numeric(frame[column])
            except (TypeError, ValueError):
                pass  # text
        save(frame, OUT / f"{name}.csv")
        print(f"{name}: {len(frame)} rows", flush=True)
        results[name] = frame
    connection.close()
    return results


def load_of(frame, keys):
    """Trip-weighted load in percent, with the trips behind it."""
    sums = frame.assign(full=frame.load_percentage * frame.trips_measured).groupby(keys)[
        ["full", "trips_measured"]].sum()
    return pd.DataFrame({"load": 100 * sums.full / sums.trips_measured, "trips": sums.trips_measured})


def route_table():
    """Riders and speed per route, calculated without SQL."""
    profile = pd.read_parquet(PROCESSED / "bus_route_profile.parquet")
    speeds = pd.read_parquet(PROCESSED / "bus_segment_speeds.parquet", columns=[
        "segment_id", "day_number", "hour", "total_miles", "total_minutes"])
    segments = pd.read_parquet(PROCESSED / "bus_segments.parquet")[
        ["segment_id", "route_id", "route_type", "from_stop_id", "to_stop_id"]]
    routes = pd.read_parquet(PROCESSED / "bus_routes.parquet").set_index("route_id")
    speeds = speeds[speeds.day_number <= 5].merge(segments, on="segment_id")
    speeds["type"] = speeds.route_id.map(routes.primary_route_type)
    profile = profile[profile.day_number <= 5]
    days = pd.date_range("2023-01-01", "2023-12-31").day_of_week.isin(range(5)).sum()

    stops = pd.read_parquet(PROCESSED / "bus_stops.parquet")
    unnamed = stops.stop_id[~stops.has_location]  # two Q60 segments that Q4 and Q5 leave out
    named = ~speeds.from_stop_id.isin(unnamed) & ~speeds.to_stop_id.isin(unnamed)

    def mph(frame, keys):
        """Speed as total distance divided by total time for each group."""
        sums = frame.groupby(keys)[["total_miles", "total_minutes"]].sum()
        return 60 * sums.total_miles / sums.total_minutes

    table = pd.DataFrame({"type": routes.primary_route_type, "borough": routes.borough,
                          "riders": profile.groupby("route_id").riders.sum() / days,
                          "mph": mph(speeds, "route_id"),
                          "miles": speeds.groupby("route_id").total_miles.sum(),
                          "minutes": speeds.groupby("route_id").total_minutes.sum(),
                          "mph_without_school": mph(speeds[~speeds.route_type.str.startswith("School")],
                                                    "route_id"),
                          "mph_named_stops": mph(speeds[named], "route_id")}).dropna(subset=["mph"])
    hours = pd.DataFrame({
        "riders": profile.groupby([profile.route_id.map(routes.primary_route_type).rename("type"),
                                   "hour"]).riders.sum() / days,
        "mph": mph(speeds, ["type", "hour"])})
    return table, hours


def busy_and_slow(table, speed="mph"):
    """Above the median riders and below the median speed of the same route type."""
    groups = table.groupby("type")
    return ((table.riders > groups.riders.transform("median"))
            & (table[speed] < groups[speed].transform("median")))


def check(q, table, hours, load):
    """Calculate every query result again in Pandas and compare."""
    checks = {}
    ours = q["q6_1_busy_and_slow_routes"].set_index("route_id").reindex(table.index)
    checks["q6_1 riders"] = close(table.riders, ours.riders_per_day, 0.51)
    checks["q6_1 speed"] = close(table.mph, ours.speed_mph, 0.0051)
    checks["q6_1 busy and slow"] = (busy_and_slow(table) == (ours.quadrant == "Busy and slow")).all()

    # Q6: quieter half against busier half, and speed by hour.
    halves = q["q6_2_busy_against_quiet"].set_index("route_type")
    checks["q6_2 routes"] = halves.routes.to_dict() == table.type.value_counts().to_dict()
    half = table.riders.groupby(table.type).rank(method="first") > (
        table.type.map(table.type.value_counts()) + 1) // 2
    sums = table.groupby(["type", half])[["miles", "minutes"]].sum()
    checks["q6_2 speed"] = close((60 * sums.miles / sums.minutes).unstack(),
                                 halves[["quieter_half_mph", "busier_half_mph"]], 0.0051)
    cells = q["q6_3_busy_hours"].set_index(["route_type", "hour"])
    expected = hours.reindex(cells.index)
    checks["q6_3 riders"] = close(expected.riders, cells.riders_per_day, 0.51)
    checks["q6_3 speed"] = close(expected.mph, cells.speed_mph, 0.0051)

    # Q7: load by route, by hour and by direction.
    weekday = load[load.day_type == "Weekday"]
    routes = load_of(weekday, ["route_id", "direction"])
    ours = q["q7_1_fullest_and_emptiest_routes"].set_index(["route_id", "direction"]).reindex(routes.index)
    checks["q7_1 load"] = close(routes.load, ours.load_percent, 0.051)
    checks["q7_1 trips"] = (routes.trips == ours.trips_measured).all()
    cells = load_of(weekday, ["route_id", "direction", "hour"]).query("trips >= @MIN_TRIPS")
    ends = cells.load.groupby(["route_id", "direction"]).agg(["max", "min", "size"])
    ours = q["q7_2_fullest_and_emptiest_hour"].set_index(["route_id", "direction"]).reindex(ends.index)
    checks["q7_2 loads"] = close(ends[["max", "min"]], ours[["fullest_percent", "emptiest_percent"]], 0.051)
    checks["q7_2 hours"] = (ends["size"] == ours.hours_compared).all()
    ours = q["q7_3_load_by_hour"].set_index(["day_type", "hour"])
    checks["q7_3 load"] = close(load_of(load, ["day_type", "hour"]).load, ours.load_percent, 0.051)
    peaks = weekday.assign(peak=weekday.hour.map({7: "AM", 8: "AM", **dict.fromkeys(range(14, 19), "PM")}))
    peaks = load_of(peaks.dropna(subset=["peak"]), ["home", "direction", "peak"]).query("trips >= @MIN_TRIPS")
    ours = q["q7_4_load_by_direction"].set_index(["home_borough", "direction", "peak"]).reindex(peaks.index)
    checks["q7_4 load"] = close(peaks.load, ours.load_percent, 0.051)
    return {name: bool(passed) for name, passed in checks.items()}


def check_dashboard(q, load):
    """Dashboard 3 reads Vincent's views. Its formulas must give the same KPIs as the queries."""
    files, views = connect_files(), read_sql("export_views.sql")
    for name in ("v_d3_route_speed", "v_d3_express_load"):
        files.execute(views[name])
    routes = files.execute("SELECT * FROM v_d3_route_speed").df().groupby("route_id").agg(
        type=("primary_route_type", "first"), riders=("riders_per_day", "sum"),
        miles=("total_miles", "sum"), minutes=("total_minutes", "sum")).query("minutes > 0")
    routes["mph"] = 60 * routes.miles / routes.minutes
    ours = q["q6_1_busy_and_slow_routes"]
    cells = files.execute("SELECT * FROM v_d3_express_load").df()
    hours = cells[(cells.day_type == "Weekday") & (cells.trips_measured >= MIN_TRIPS)]
    average = (load.load_percentage * load.trips_measured).sum() / load.trips_measured.sum()
    return {
        "dashboard 3 busy and slow": set(routes.index[busy_and_slow(routes)])
        == set(ours.route_id[ours.quadrant == "Busy and slow"]),
        "dashboard 3 fullest hour": close(100 * (hours.load_times_trips / hours.trips_measured).max(),
                                          q["q7_2_fullest_and_emptiest_hour"].fullest_percent.max(), 0.051),
        "dashboard 3 average load": close(cells.load_times_trips.sum() / cells.trips_measured.sum(),
                                          average, 1e-4)}


def describe(q, table, load):
    """Calculate the statistics on busy routes and express load used in the report."""
    weekday = load[load.day_type == "Weekday"]
    routes = load_of(weekday, ["route_id", "direction"]).load
    cells = load_of(weekday, ["route_id", "direction", "hour"])
    kept = cells[cells.trips >= MIN_TRIPS]
    fullest = kept.load.groupby(["route_id", "direction"]).max()

    def top(minimum):
        """The fullest hour if at least this many trips are required."""
        name = cells.load[cells.trips >= minimum].idxmax()
        return {"route_direction_hour": [name[0], name[1], int(name[2])],
                "load": round(cells.load[name], 1), "trips": int(cells.trips[name])}

    halves = {name: load_of(part, ["route_id", "direction"]).load for name, part in
              (("first", weekday[weekday.week_start_key < 20230701]),
               ("second", weekday[weekday.week_start_key >= 20230701]))}
    trips = weekday.trips_measured
    both = load_of(load, ["day_type", "route_id", "direction"]).load.unstack("day_type").dropna()
    local = table[table.type == "Local"]
    slow = busy_and_slow(table)
    return {
        "q6": {
            "busy_and_slow": {"all": int(slow.sum()), "routes": len(table),
                              "percent_of_riders": round(100 * table.riders[slow].sum() / table.riders.sum(), 1),
                              "changed_without_school_trips": int((slow != busy_and_slow(table, "mph_without_school")).sum()),
                              "changed_without_unnamed_stops": int((slow != busy_and_slow(table, "mph_named_stops")).sum())},
            "rank_correlation_riders_speed": {
                name: round(part.riders.corr(part.mph, method="spearman"), 2)
                for name, part in table.groupby("type")},
            "same_for_local_routes_by_borough": {
                name: round(part.riders.corr(part.mph, method="spearman"), 2)
                for name, part in local.groupby("borough")}},
        "q7": {
            "route_directions": len(routes),
            "route_average": {f"p{p}": round(np.percentile(routes, p), 1) for p in (10, 25, 50, 75, 90)},
            "fullest_hour": {f"p{p}": round(np.percentile(fullest, p), 1) for p in (10, 25, 50, 75, 90)},
            "fullest_hour_at_least": {str(p): int((fullest >= p).sum()) for p in (50, 60, 70, 80)},
            "top_by_minimum_trips": {str(m): top(m) for m in (1, 20, 30, 50, 100, 200)},
            "weekday_cells": len(cells), "cells_kept": len(kept),
            "percent_trips_kept": round(100 * kept.trips.sum() / cells.trips.sum(), 1),
            # A row is the average of one route, direction, hour and week, not a single bus.
            "percent_of_trips_in_rows_at_least": {
                str(p): round(100 * trips[weekday.load_percentage >= p / 100].sum() / trips.sum(), 1)
                for p in (70, 100)},
            "routes_with_both_day_types": {"route_directions": len(both),
                                           **both.median().round(1).to_dict()},
            "april_june_against_july_september": {
                "rank_correlation": round(halves["first"].corr(halves["second"], method="spearman"), 2),
                "median_load": [round(part.median(), 1) for part in halves.values()]}}}


def draw_heatmap(load):
    """The route directions with the fullest hours, as in chart B of dashboard 3."""
    cells = load_of(load[load.day_type == "Weekday"], ["route_id", "direction", "hour"])
    grid = cells.load.where(cells.trips >= MIN_TRIPS).unstack("hour").reindex(columns=range(24))
    grid = grid.loc[grid.max(axis=1).nlargest(SHOWN).index]
    figure, axis = plt.subplots(figsize=(11, 6))
    colors = BLUES.with_extremes(bad="#f1f1f1")
    image = axis.imshow(grid, cmap=colors, vmin=0, vmax=100, aspect="auto")
    for row, values in enumerate(grid.to_numpy()):
        for hour, value in enumerate(values):
            if not np.isnan(value):
                axis.text(hour, row, f"{value:.0f}", ha="center", va="center", fontsize=8,
                          color="white" if value > 50 else INK)
    axis.grid(False)
    axis.set_xticks(range(0, 24, 2), [f"{hour:02d}:00" for hour in range(0, 24, 2)])
    axis.set_yticks(range(len(grid)), [f"{route} {direction}" for route, direction in grid.index])
    bar = figure.colorbar(image, ax=axis, pad=0.02)
    bar.set_label("Average load (%)", color=SOFT)
    bar.outline.set_visible(False)
    finish(figure, axis, "The fullest express routes come close to full in only a few hours",
           f"Weekday load of the {SHOWN} route directions with the fullest hours, April to September 2023. "
           f"Grey: fewer than {MIN_TRIPS} measured trips", "q7_express_load")


def main():
    """Run and check the queries, then save the statistics and draw the chart."""
    OUT.mkdir(parents=True, exist_ok=True)
    load = pd.read_parquet(PROCESSED / "express_load.parquet")
    load["load_percentage"] = load.load_percentage.round(2)
    borough = pd.read_parquet(PROCESSED / "bus_routes.parquet").set_index("route_id").borough
    load["home"] = load.route_id.map(borough).replace("Other", "Staten Island")
    results = run_queries()
    table, hours = route_table()
    checks = {**check(results, table, hours, load), **check_dashboard(results, load)}
    summary = {"checks": checks, **describe(results, table, load)}
    (EDA / "q6_q7_results.json").write_text(json.dumps(summary, indent=2), "utf-8")
    draw_heatmap(load)
    failed = [name for name, passed in checks.items() if not passed]
    print(f"{len(checks) - len(failed)} of {len(checks)} checks passed")
    if failed:
        raise SystemExit(f"Failed: {failed}")


if __name__ == "__main__":
    main()
