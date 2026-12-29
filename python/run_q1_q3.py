"""Run sql/q1_q3.sql and sql/export_views.sql on the cleaned files and check the results.

The SQL is written for the project's MySQL database. DuckDB can run the same files directly on
the Parquet tables, so the logic can be tested without a database. The Q1-Q3 results are
compared with the Pandas results in outputs/eda/, and the views with the source tables.
Results go to outputs/sql/, and the files for Tableau to
data/processed/tableau/.

With --mysql, the same SQL also runs in the project database. If both engines agree, the files
for Tableau are written from MySQL.

Usage: python python/run_q1_q3.py            # DuckDB
       python python/run_q1_q3.py --mysql    # also in the project database (load it first)
"""
import argparse
import json
import re
import time

import duckdb
import numpy as np
import pandas as pd

from common import OUTPUTS, PROCESSED, ROOT

OUT, EDA, TABLEAU = OUTPUTS / "sql", OUTPUTS / "eda", PROCESSED / "tableau"  # not committed
CLUSTERS = {"bus_clusters": "q8_bus_clusters.csv", "station_clusters": "q8_station_clusters.csv"}
MODES = ["Bus", "Subway"]
VIEW_KEYS = {
    "v_d1_hourly": ["mode", "borough", "route_type", "day_number", "hour"],
    "v_d1_daily": ["date", "mode", "borough", "route_type"],
    "v_d1_routes": ["route_id"],
    "v_d1_stations": ["complex_id"],
    "v_d2_speed": ["borough", "route_type", "hour"],
    "v_d2_segments": ["segment_id"],
    "v_d3_route_speed": ["route_id", "time_period"],
    "v_d3_express_load": ["route_id", "direction", "day_type", "hour"],
    "v_d3_group_hours": ["kind", "cluster", "hour"],
    "v_d3_places": ["kind", "place_id"],
}


def read_sql(name):
    """Return {query name: SQL text} for one file in sql/."""
    text = (ROOT / "sql" / name).read_text("utf-8")
    pieces = re.split(r"^-- name: (\w+)\s*$", text, flags=re.M)[1:]
    code = [re.sub(r"--.*", "", body).split(";")[0].strip() for body in pieces[1::2]]
    return dict(zip(pieces[::2], code))


def connect():
    """Open DuckDB with one view for each cleaned file."""
    connection = duckdb.connect(config={"memory_limit": "1GB", "threads": 1})
    for path in PROCESSED.glob("*.parquet"):
        connection.execute(f"CREATE VIEW {path.stem} AS "
                           f"SELECT * FROM read_parquet('{path.as_posix()}')")
    for table, name in CLUSTERS.items():  # complex_id is text, although most look like numbers
        key = "route_id" if table == "bus_clusters" else "complex_id"
        connection.execute(f"CREATE VIEW {table} AS SELECT * FROM read_csv("
                           f"'{(EDA / name).as_posix()}', types={{'{key}': 'VARCHAR'}})")
    return connection


def save(frame, path):
    """Save a result as CSV."""
    frame.convert_dtypes().to_csv(path, index=False)  # writes whole numbers as 63, not 63.0


def run(connection):
    """Run all queries and export views in DuckDB and save the results."""
    queries, views = {}, {}
    for name, query in read_sql("q1_q3.sql").items():
        queries[name] = connection.execute(query).df()
        save(queries[name], OUT / f"{name}.csv")
        print(f"{name}: {len(queries[name]):,} rows", flush=True)
    for name, query in read_sql("export_views.sql").items():
        connection.execute(query)
        order = ", ".join(VIEW_KEYS[name])
        views[name] = connection.execute(f"SELECT * FROM {name} ORDER BY {order}").df()
        save(views[name], TABLEAU / f"{name}.csv")
        size = (TABLEAU / f"{name}.csv").stat().st_size / 1024
        print(f"{name}: {len(views[name]):,} rows, {size:,.0f} KB", flush=True)
    return queries, views


def run_in_mysql(duck):
    """Run the same SQL in the project database. `duck` has the DuckDB result of every name."""
    from load_database import connect as connect_mysql

    connection = connect_mysql()
    cursor = connection.cursor()
    results = {}
    for name, query in {**read_sql("q1_q3.sql"), **read_sql("export_views.sql")}.items():
        started = time.time()
        cursor.execute(query)
        if name in VIEW_KEYS:  # the statement above only created the view
            cursor.execute(f"SELECT * FROM {name} ORDER BY {', '.join(VIEW_KEYS[name])}")
        frame = pd.DataFrame(cursor.fetchall(), columns=cursor.column_names)
        for column, kind in duck[name].dtypes.items():
            if pd.api.types.is_numeric_dtype(kind):  # MySQL returns exact decimals
                frame[column] = frame[column].astype(float).astype(kind)
        results[name] = frame
        print(f"MySQL {name}: {len(frame):,} rows in {time.time() - started:.1f}s", flush=True)
    connection.close()
    return results


def same_result(expected, found, keys=None):
    """Compare two results value by value, allowing one unit of the last rounded decimal."""
    if list(expected.columns) != list(found.columns) or len(expected) != len(found):
        return False
    if keys:  # the engines sort text in different ways
        expected, found = (f.sort_values(keys, ignore_index=True) for f in (expected, found))
    for column in expected:
        if pd.api.types.is_numeric_dtype(expected[column]):
            values = expected[column].dropna().astype(float).round(6)
            decimals = max((len(np.format_float_positional(v, trim="-").partition(".")[2])
                            for v in values.unique()), default=0)
            if not close(expected[column], found[column], 1.001 * 10.0 ** -decimals if decimals else 0):
                return False
        elif column == "date":
            if (pd.to_datetime(expected.date) != pd.to_datetime(found.date)).any():
                return False
        elif expected[column].tolist() != found[column].tolist():
            return False
    return True


def close(expected, actual, tolerance):
    """True if both sets of numbers have the same shape and agree within the tolerance."""
    expected, actual = np.asarray(expected, float), np.asarray(actual, float)
    return bool(expected.shape == actual.shape
                and np.allclose(expected, actual, atol=tolerance, rtol=1e-9, equal_nan=True))


def check_queries(q):
    """Compare Q1-Q3 with the Pandas results, which were calculated separately."""
    checks = {}
    demand = json.loads((EDA / "subway_demand.json").read_text("utf-8"))
    ranking = json.loads((EDA / "q3_results.json").read_text("utf-8"))
    shares = pd.read_csv(EDA / "bus_subway_hourly_share.csv", index_col="hour")
    index = pd.read_csv(EDA / "bus_subway_month_index.csv", index_col="month")
    for mode in MODES:
        grid = pd.read_csv(EDA / f"{mode.lower()}_hour_by_day.csv", index_col="day_of_week")
        ours = q["q1_1_riders_by_hour_and_day"].query("mode == @mode").pivot(
            index="day_of_week", columns="hour", values="riders_per_hour").loc[grid.index]
        checks[f"q1_1 {mode} grid"] = close(grid, ours, 0.56)
        slot, top = demand[mode]["busiest_slot"], ours.stack().idxmax()
        checks[f"q1_1 {mode} busiest hour"] = top == (slot["day"], slot["hour"])

        hours = q["q1_2_weekday_peak_hours"].query("mode == @mode").set_index("hour")
        checks[f"q1_2 {mode} shares"] = close(shares[mode], hours.percent_of_riders, 0.0051)
        checks[f"q1_2 {mode} peak hours"] = (
            hours.index[hours.is_peak_hour == 1].tolist() == demand[mode]["peak_hours"])

        days = q["q1_3_riders_by_day_type"].query("mode == @mode").set_index("day_type")
        checks[f"q1_3 {mode} riders per day"] = close(
            list(demand[mode]["average_riders_per_day"].values()),
            days.riders_per_day[list(demand[mode]["average_riders_per_day"])], 0.51)
        checks[f"q1_3 {mode} total"] = int(days.riders_2023.sum()) == demand[mode]["riders"]
        checks[f"q1_3 {mode} weekend percent"] = close(
            demand[mode]["weekend_percent_of_weekday"], days.percent_of_weekday["Weekend"], 0.051)

        months = pd.read_csv(EDA / f"{mode.lower()}_month_by_day_type.csv", index_col="month")
        ours = q["q2_1_riders_by_month"].query("mode == @mode").set_index("month")
        checks[f"q2_1 {mode} months"] = close(
            months[["Weekday", "Weekend"]],
            ours[["weekday_riders_per_day", "weekend_riders_per_day"]], 1)  # SQL rounds .5 up
        checks[f"q2_1 {mode} index"] = close(index[mode], ours.weekday_index, 0.051)
        checks[f"q2_1 {mode} change"] = close(
            100 * months.Weekday.pct_change(), ours.percent_change, 0.051)

    for name, key, file in (("q3_1_busiest_routes", "route_id", "q3_routes.csv"),
                            ("q3_2_busiest_stations", "complex_id", "q3_stations.csv")):
        expected, ours = pd.read_csv(EDA / file, dtype={key: str}).head(20), q[name]
        checks[f"{name[:4]} same order"] = expected[key].tolist() == ours[key].tolist()
        checks[f"{name[:4]} riders"] = expected.riders_2023.tolist() == ours.riders_2023.tolist()
        columns = ["weekday_riders_per_day", "weekend_riders_per_day"]
        checks[f"{name[:4]} averages"] = close(expected[columns], ours[columns], 0.51)
        checks[f"{name[:4]} shares"] = close(100 * expected[["share", "cumulative_share"]],
                                             ours[["percent_of_riders", "percent_so_far"]], 0.0101)
    half = q["q3_3_places_carrying_half"].set_index("kind")
    boroughs = q["q3_4_riders_by_borough"].set_index(["kind", "borough"])
    for kind, part in (("Bus routes", "routes"), ("Stations", "stations")):
        result = ranking[part]
        checks[f"q3_3 {kind}"] = half.loc[kind, ["places", "places_for_half"]].tolist() == [
            result["places"], result["places_carrying_half_of_riders"]]
        ours = boroughs.loc[kind]
        checks[f"q3_4 {kind}"] = {b: [v["places"], v["riders"]] for b, v in result["by_borough"].items()
                                  } == {b: [int(r.places), int(r.riders_2023)] for b, r in ours.iterrows()}
    return checks


def mph(frame):
    """Speed as total distance divided by total time."""
    return frame.total_miles / (frame.total_minutes / 60)


def check_views(connection, q, v):
    """Every view must have a unique key and lead Tableau to the same numbers as the queries."""
    checks = {f"{name} key": bool(not v[name].duplicated(keys).any() and v[name][keys].notna().all(axis=None))
              for name, keys in VIEW_KEYS.items()}

    def one(query):
        """First row of a query result."""
        return connection.execute(query).fetchone()

    # Dashboard 1: apply the Tableau formulas and compare with the queries.
    cells = v["v_d1_hourly"].groupby(["mode", "day_number", "hour"]).agg(
        riders=("riders", "sum"), days=("days", "max"), least=("days", "min"))
    expected = q["q1_1_riders_by_hour_and_day"].set_index(["mode", "day_number", "hour"])
    expected = expected.reindex(cells.index)
    checks["v_d1_hourly formula"] = close(expected.riders_per_hour, cells.riders / cells.days, 0.051)
    checks["v_d1_hourly days"] = (cells.days == cells.least).all() and (cells.days == expected.days).all()
    daily = v["v_d1_daily"]
    totals = q["q1_3_riders_by_day_type"].groupby("mode").riders_2023.sum()
    checks["v_d1_daily total"] = (daily.groupby("mode").riders.sum() == totals).all()
    months = daily[daily.day_type == "Weekday"].groupby(["mode", "month"]).agg(
        riders=("riders", "sum"), days=("date", "nunique"))
    checks["v_d1_daily formula"] = close(q["q2_1_riders_by_month"].weekday_riders_per_day,
                                         months.riders / months.days, 0.51)
    for name, table in (("v_d1_routes", "bus_ridership"), ("v_d1_stations", "subway_ridership")):
        checks[f"{name} total"] = v[name].riders_2023.sum() == one(f"SELECT SUM(ridership) FROM {table}")[0]
    stations = v["v_d1_stations"]
    checks["v_d1_stations without data"] = stations.riders_2023.isna().sum() == 19

    # Dashboard 2: the views must repeat Mohab's results.
    speed = v["v_d2_speed"]
    mohab = pd.read_csv(OUT / "q4_1_speed_by_borough_and_period.csv").set_index(["borough", "time_period"])
    ours = speed[speed.route_type != "Express"].groupby(["borough", "time_period"])[
        ["segment_trips", "total_miles", "total_minutes"]].sum().reindex(mohab.index)
    checks["v_d2_speed as q4_1"] = close(mohab.speed_mph, mph(ours), 0.0051)
    checks["v_d2_speed trips as q4_1"] = (mohab.segment_trips == ours.segment_trips).all()
    segments = v["v_d2_segments"]
    mohab = pd.read_csv(OUT / "q5_1_loss_by_borough.csv")
    for peak, columns in (("AM peak", "am"), ("PM peak", "pm")):
        sums = segments.dropna(subset=[f"{columns}_minutes"]).groupby("borough")[
            [f"{columns}_minutes", f"{columns}_baseline_minutes"]].agg(["sum", "size"])
        part = mohab[mohab.peak == peak].set_index("borough").reindex(sums.index)
        minutes = sums[f"{columns}_minutes"]["sum"]
        baseline = sums[f"{columns}_baseline_minutes"]["sum"]
        checks[f"v_d2_segments {peak} as q5_1"] = (
            close(part.percent_speed_lost, 100 * (1 - baseline / minutes), 0.051)
            and close(part.bus_hours_lost, (minutes - baseline) / 60, 0.51)
            and (part.segments == sums[f"{columns}_minutes"]["size"]).all())
    worst = segments.assign(lost=segments.peak_minutes - segments.baseline_minutes).nlargest(20, "lost")
    mohab = pd.read_csv(OUT / "q5_2_worst_segments.csv")
    checks["v_d2_segments as q5_2"] = (worst.segment_id.tolist() == mohab.segment_id.tolist()
                                       and close(mohab.bus_hours_lost, worst.lost / 60, 0.51))
    bands = pd.read_csv(OUT / "q5_3_how_common.csv").set_index("speed_lost")
    checks["v_d2_segments as q5_3"] = len(segments) == bands.segments.sum()
    lost = segments.peak_minutes - segments.baseline_minutes
    share = lost / segments.peak_minutes
    summary = json.loads((OUT / "q4_q5_checks.json").read_text("utf-8"))["summary"]
    checks["KPI percent of speed lost"] = close(
        summary["percent_speed_lost"], 100 * lost.sum() / segments.peak_minutes.sum(), 1e-4)
    checks["KPI bus-hours lost"] = close(bands.bus_hours_lost.sum(), lost.sum() / 60, 2.6)
    checks["KPI segments losing 20% or more"] = (
        (share >= 0.2).sum() == bands.segments[["4 20% to 30%", "5 30% or more"]].sum())
    checks["Map segments losing 30% or more"] = (
        (share >= 0.3).sum() == bands.segments["5 30% or more"])
    periods = pd.read_csv(OUT / "q4_1_speed_by_borough_and_period.csv")
    slowest = periods.loc[periods.speed_mph.idxmin()]
    checks["KPI slowest borough"] = (slowest.borough, slowest.time_period) == ("Manhattan", "5 PM peak")

    # Dashboard 3: nothing may be lost or counted twice in the joins.
    routes = v["v_d3_route_speed"]
    riders, days = one("SELECT (SELECT SUM(riders) FROM bus_route_profile WHERE day_number <= 5), "
                       "(SELECT COUNT(*) FROM calendar WHERE day_number <= 5)")
    checks["v_d3_route_speed riders"] = close(riders / days, routes.riders_per_day.sum(), 2)
    miles = one("SELECT SUM(total_miles), SUM(total_minutes) FROM bus_segment_speeds WHERE day_number <= 5")
    checks["v_d3_route_speed miles"] = close(miles, routes[["total_miles", "total_minutes"]].sum(), 2)
    load = v["v_d3_express_load"]
    trips, weighted = one("SELECT SUM(trips_measured), SUM(load_percentage * trips_measured) FROM express_load")
    checks["v_d3_express_load totals"] = close([trips, weighted],
                                               load[["trips_measured", "load_times_trips"]].sum(), 0.2)
    q8 = json.loads((EDA / "q8_results.json").read_text("utf-8"))
    hours, places = v["v_d3_group_hours"], v["v_d3_places"]
    for kind, part in (("Bus routes", "bus"), ("Stations", "station")):
        for cluster, expected in q8[part]["clusters"].items():
            row = hours[(hours.kind == kind) & (hours.cluster == cluster)].set_index("hour")
            checks[f"v_d3_group_hours {cluster}"] = (
                len(row) == 24 and close(1, row.share.sum(), 1e-4)
                and close([expected["share_05_09"], expected["share_15_19"]],
                          [row.share.loc[5:9].sum(), row.share.loc[15:19].sum()], 1e-4)
                and set(row.places) == {int(((places.kind == kind) & (places.cluster == cluster)).sum())})
    spots = places[places.kind == "Stations"]
    evening = spots.weekday_riders_per_day[spots.cluster == "Evening"].sum()
    checks["KPI riders at Evening stations"] = close(  # dashboard 3
        q8["station"]["clusters"]["Evening"]["share_of_weekday_riders"],
        evening / spots.weekday_riders_per_day.sum(), 1e-6)
    checks["v_d3_places stations have a location"] = bool(spots[["latitude", "longitude"]].notna().all(axis=None))
    return checks


def report(checks, name, **extra):
    """Save the results of the checks and stop if one failed."""
    checks = {check: bool(passed) for check, passed in checks.items()}
    (OUT / name).write_text(json.dumps({"checks": checks, **extra}, indent=2), "utf-8")
    failed = [check for check, passed in checks.items() if not passed]
    print(f"{len(checks) - len(failed)} of {len(checks)} checks passed")
    if failed:
        raise SystemExit(f"Failed: {failed}")


def main():
    """Run and check the queries in DuckDB and, if asked, in MySQL."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql", action="store_true", help="also run in the project database")
    use_mysql = parser.parse_args().mysql
    OUT.mkdir(parents=True, exist_ok=True)
    TABLEAU.mkdir(parents=True, exist_ok=True)
    connection = connect()
    queries, views = run(connection)
    report({**check_queries(queries), **check_views(connection, queries, views)},
           "q1_q3_checks.json", view_rows={name: len(frame) for name, frame in views.items()})
    if not use_mysql:
        return
    duck = {**queries, **views}
    results = run_in_mysql(duck)
    queries, views = ({name: results[name] for name in part} for part in (queries, views))
    matches = {f"{name} matches DuckDB": same_result(duck[name], results[name], VIEW_KEYS.get(name))
               for name in duck}
    report({**check_queries(queries), **check_views(connection, queries, views), **matches},
           "q1_q3_mysql_checks.json")
    for name, frame in views.items():
        save(frame, TABLEAU / f"{name}.csv")
    print("The files for Tableau now come from MySQL")


if __name__ == "__main__":
    main()
