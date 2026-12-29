"""Run sql/q4_q5.sql on the cleaned files and check it with a separate Pandas calculation.

The queries are written for the project's MySQL database. DuckDB can run the same
file directly on the Parquet tables, so the logic can be tested without a database.
Results go to outputs/sql/ and the charts to outputs/eda/.

Usage: python python/run_q4_q5.py            # DuckDB
       python python/run_q4_q5.py --mysql    # the project database, compared with both
"""
import argparse
import json
import re
import time
from decimal import Decimal

import duckdb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import OUTPUTS, PERIOD_BY_HOUR, PROCESSED, ROOT
from eda_bus import BLUES, INK, SERIES, SOFT, finish

TABLES = ["bus_segment_speeds", "bus_segments", "bus_routes", "bus_stops"]
OUT = OUTPUTS / "sql"
PEAK, LATE = [7, 8, 14, 15, 16, 17, 18], [21, 22, 23]


def read_queries():
    """Split the SQL file into its named queries."""
    text = (ROOT / "sql" / "q4_q5.sql").read_text("utf-8")
    pieces = re.split(r"^-- name: (\w+)\s*$", text, flags=re.M)[1:]
    return {name: body.split(";")[0] for name, body in zip(pieces[::2], pieces[1::2])}


def run_queries():
    """Run the six queries in DuckDB and save the results."""
    connection = duckdb.connect(config={"memory_limit": "1GB", "threads": 1})
    for table in TABLES:
        path = (PROCESSED / f"{table}.parquet").as_posix()
        connection.execute(f"CREATE VIEW {table} AS SELECT * FROM read_parquet('{path}')")
    results = {}
    for name, query in read_queries().items():
        results[name] = connection.execute(query).df()
        results[name].to_csv(OUT / f"{name}.csv", index=False)
        print(f"{name}: {len(results[name])} rows", flush=True)
    return results


def run_in_mysql():
    """Run the same queries in the project database (load it first)."""
    from load_database import connect

    connection = connect()
    cursor = connection.cursor()
    results = {}
    for name, query in read_queries().items():
        started = time.time()
        cursor.execute(query)
        frame = pd.DataFrame(cursor.fetchall(), columns=cursor.column_names)
        for column in frame.columns:  # MySQL returns exact decimals, Pandas needs numbers
            if frame[column].map(lambda value: isinstance(value, Decimal)).any():
                frame[column] = frame[column].astype(float)
        results[name] = frame
        print(f"{name}: {len(frame)} rows in {time.time() - started:.1f}s", flush=True)
    connection.close()
    return results


def same_as_saved(results):
    """Compare MySQL results with the saved DuckDB results, allowing one unit of rounding."""
    checks = {}
    for name, frame in results.items():
        saved = pd.read_csv(OUT / f"{name}.csv")
        same = list(saved.columns) == list(frame.columns) and len(saved) == len(frame)
        for column in saved.columns if same else []:
            if pd.api.types.is_numeric_dtype(saved[column]):
                step = 10.0 ** -max(len(str(v).partition(".")[2]) for v in saved[column])
                step = 0 if column.endswith("_id") else step
                same &= np.allclose(saved[column].astype(float), frame[column].astype(float),
                                    atol=step * 1.001, rtol=0)
            else:
                same &= saved[column].astype(str).tolist() == frame[column].astype(str).tolist()
        checks[f"{name} matches DuckDB"] = bool(same)
    return checks


def mph(frame):
    """Speed as total distance divided by total time."""
    return frame.total_miles / (frame.total_minutes / 60)


def check(results):
    """Recalculate every query in Pandas, written independently of the SQL."""
    tables = {t: pd.read_parquet(PROCESSED / f"{t}.parquet") for t in TABLES[1:]}
    speeds = pd.read_parquet(PROCESSED / "bus_segment_speeds.parquet", columns=[
        "segment_id", "day_number", "hour", "trips", "total_miles", "total_minutes"])
    speeds = speeds[speeds.day_number <= 5].merge(tables["bus_segments"], on="segment_id")
    stops = tables["bus_stops"]
    unnamed = stops.stop_id[~stops.has_location]
    speeds = speeds[~speeds.route_type.str.startswith("School")
                    & ~speeds.from_stop_id.isin(unnamed) & ~speeds.to_stop_id.isin(unnamed)]
    speeds = speeds.merge(tables["bus_routes"][["route_id", "borough"]], on="route_id")
    amounts, checks = ["trips", "total_miles", "total_minutes"], {}

    def compare(name, expected, actual, tolerance):
        """Record whether SQL and Pandas give the same numbers."""
        expected, actual = np.asarray(expected, float), np.asarray(actual, float)
        checks[name] = bool(len(expected) == len(actual)
                            and np.allclose(expected, actual, atol=tolerance, rtol=1e-9))

    speeds["time_period"] = speeds.hour.map(PERIOD_BY_HOUR)
    q = results["q4_1_speed_by_borough_and_period"]
    ordinary = speeds[speeds.route_type != "Express"]
    table = mph(ordinary.groupby(["borough", "time_period"])[amounts].sum())
    keys = pd.MultiIndex.from_arrays([q.borough, q.time_period.str[2:]])
    compare("q4_1 speed", table.reindex(keys), q.speed_mph, 0.0051)
    checks["q4_1 trips"] = int(q.segment_trips.sum()) == int(ordinary.trips.sum())

    q = results["q4_2_slowest_hour"]
    hourly = speeds.groupby(["segment_id", "hour"])[amounts].sum()
    hourly = mph(hourly[hourly.trips >= 50]).round(4).unstack()
    hourly = hourly[hourly.notna().sum(axis=1) >= 12]
    compare("q4_2 segments", hourly.idxmin(axis=1).value_counts().sort_index(), q.segments, 0)

    q = results["q4_3_slowest_stop_pairs"]
    pairs = speeds.groupby(["from_stop_id", "to_stop_id"])[amounts].sum()
    pairs = pairs[(pairs.trips >= 2500) & (pairs.total_miles / pairs.trips >= 0.25)]
    slowest = mph(pairs).nsmallest(20).sort_index()
    q = q.set_index(["from_stop_id", "to_stop_id"]).speed_mph.sort_index()
    checks["q4_3 same stop pairs"] = slowest.index.equals(q.index)
    compare("q4_3 speed", slowest, q, 0.0051)

    late = speeds[speeds.hour.isin(LATE)].groupby("segment_id")[amounts].sum()
    late = late[late.trips >= 250]

    def losses(hours):
        """Time lost by each segment, compared with its own late-evening speed."""
        peak = speeds[speeds.hour.isin(hours)].groupby("segment_id")[amounts].sum()
        peak = peak[peak.trips >= 250].join(late.add_suffix("_late"), how="inner")
        late_mph = peak.total_miles_late / (peak.total_minutes_late / 60)
        peak["baseline"] = peak.total_miles / late_mph * 60
        peak["lost"] = peak.total_minutes - peak.baseline
        return peak.join(speeds.groupby("segment_id").borough.first())

    q = results["q5_1_loss_by_borough"]
    for label, hours in (("AM peak", [7, 8]), ("PM peak", [14, 15, 16, 17, 18])):
        part = q[q.peak == label].set_index("borough")
        grouped = losses(hours).groupby("borough")[["total_minutes", "baseline", "lost"]].sum()
        grouped = grouped.reindex(part.index)
        compare(f"q5_1 {label} percent", 100 * grouped.lost / grouped.total_minutes,
                part.percent_speed_lost, 0.051)
        compare(f"q5_1 {label} hours", grouped.lost / 60, part.bus_hours_lost, 0.51)

    both = losses(PEAK)
    q = results["q5_2_worst_segments"]
    worst = both.lost.nlargest(20)
    checks["q5_2 same segments"] = worst.index.tolist() == q.segment_id.tolist()
    compare("q5_2 hours", worst / 60, q.bus_hours_lost, 0.51)
    q = results["q5_3_how_common"]
    share = both.lost / both.total_minutes
    bands = pd.cut(share, [-np.inf, 0, 0.1, 0.2, 0.3, np.inf], labels=False)
    compare("q5_3 segments", bands.value_counts().sort_index(), q.segments, 0)
    compare("q5_3 hours", both.lost.groupby(bands).sum() / 60, q.bus_hours_lost, 0.51)

    peak_trips = speeds.trips[speeds.hour.isin(PEAK)].sum()
    summary = {
        "segments_measured": len(both),
        "share_of_peak_trips_measured": float(both.trips.sum() / peak_trips),
        "bus_hours_lost": float(both.lost.sum() / 60),
        "percent_speed_lost": float(100 * both.lost.sum() / both.total_minutes.sum()),
        "segments_measured_by_type": tables["bus_segments"].set_index("segment_id")
        .route_type.reindex(both.index).value_counts().to_dict(),
        "share_of_loss_in_worst_10_percent_of_segments": float(
            both.lost.nlargest(len(both) // 10).sum() / both.lost.sum()),
    }
    # Does the answer depend on the baseline we chose?
    for name, hours in (("20:00-23:59", [20, 21, 22, 23]), ("22:00-23:59", [22, 23]),
                        ("05:00-05:59", [5])):
        late = speeds[speeds.hour.isin(hours)].groupby("segment_id")[amounts].sum()
        late = late[late.trips >= 250]
        other = losses(PEAK)
        summary[f"baseline {name}"] = {
            "segments": len(other),
            "percent_speed_lost": float(100 * other.lost.sum() / other.total_minutes.sum()),
            "worst_20_shared_with_ours": len(set(other.lost.nlargest(20).index)
                                             & set(worst.index))}
    return checks, summary


def draw(results):
    """Draw the table of speeds by borough and the chart of the worst segments."""
    q = results["q4_1_speed_by_borough_and_period"].copy()
    grid = q.pivot(index="borough", columns="time_period", values="speed_mph")
    grid = grid.loc[grid.mean(axis=1).sort_values().index]
    figure, axis = plt.subplots(figsize=(8.5, 3.4))
    axis.imshow(-grid, aspect="auto", cmap=BLUES)
    middle = (grid.min().min() + grid.max().max()) / 2
    for y in range(grid.shape[0]):
        for x in range(grid.shape[1]):
            value = grid.iat[y, x]
            axis.text(x, y, f"{value:.1f}", ha="center", va="center",
                      color="white" if value < middle else INK)
    axis.set_xticks(range(grid.shape[1]), [c[2:] for c in grid.columns])
    axis.set_yticks(range(grid.shape[0]), grid.index)
    axis.set_xticks([x + 0.5 for x in range(grid.shape[1] - 1)], minor=True)
    axis.set_yticks([y + 0.5 for y in range(grid.shape[0] - 1)], minor=True)
    axis.grid(False)
    axis.grid(which="minor", color="white", linewidth=2)
    axis.tick_params(which="both", length=0)
    axis.spines[:].set_visible(False)
    finish(figure, axis, "Manhattan routes are slowest from early morning to evening",
           "Average weekday speed (mph) by home borough of the route, 2023. Express excluded. Darker is slower",
           "q4_speed_by_borough")

    q = results["q5_2_worst_segments"].head(10).iloc[::-1]
    names = [f"{r.route_id}  {r.from_stop.title()} to {r.to_stop.title()}".replace("207Th", "207th")
             for r in q.itertuples()]
    figure, axis = plt.subplots(figsize=(8.5, 4.4))
    axis.barh(names, q.bus_hours_lost, color=SERIES["Local"], height=0.55)
    for y, value in enumerate(q.bus_hours_lost):
        axis.text(value, y, f"  {value:,.0f}", va="center", color=INK)
    axis.xaxis.set_visible(False)
    axis.grid(False)
    axis.spines[["bottom", "left"]].set_visible(False)
    axis.tick_params(axis="y", length=0, labelcolor=INK)
    finish(figure, axis, "Long, busy segments lose the most bus time at peak",
           "Bus-hours lost on 2023 weekdays, compared with the same segment at 21:00-23:59",
           "q5_worst_segments")


def main():
    """Run the queries, compare them with Pandas and draw the charts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql", action="store_true", help="run in the project database")
    OUT.mkdir(parents=True, exist_ok=True)
    if parser.parse_args().mysql:
        results = run_in_mysql()
        checks = check(results)[0] | same_as_saved(results)
        (OUT / "q4_q5_mysql_checks.json").write_text(json.dumps(checks, indent=2), "utf-8")
        print(json.dumps(checks, indent=2))
        if not all(checks.values()):
            raise SystemExit("MySQL disagrees with Pandas or DuckDB")
        return
    results = run_queries()
    checks, summary = check(results)
    (OUT / "q4_q5_checks.json").write_text(
        json.dumps({"checks": checks, "summary": summary}, indent=2), "utf-8")
    print(json.dumps({"checks": checks, "summary": summary}, indent=2))
    if not all(checks.values()):
        raise SystemExit("SQL and Pandas disagree")
    draw(results)


if __name__ == "__main__":
    main()
