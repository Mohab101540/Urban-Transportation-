"""Write web_dashboard/data.js, the data behind the web dashboard.

The page combines rows again after every filter, so this file holds sums and the numbers to
divide by (days, minutes, trips), never ready averages. The rules are those of
sql/export_views.sql: trams are left out of the subway totals, federal holidays are a day type
of their own, and speeds use Monday to Friday without school routes and doubtful segments.

Usage: python python/build_web_dashboard.py    # needs data/processed, takes about 20 seconds
"""
import json

import numpy as np
import pandas as pd

from common import OUTPUTS, ROOT
from run_q1_q3 import connect, read_sql

OUT = ROOT / "web_dashboard" / "data.js"
BOROUGHS = ["Manhattan", "Brooklyn", "Bronx", "Queens", "Staten Island", "Other", "Unknown"]
DAY_TYPES = ["Weekday", "Weekend", "Holiday"]
HOLIDAY = 7  # day classes: 0 to 6 are Monday to Sunday, 7 is a federal holiday
MIN_TRIPS = 50  # an hour of one segment needs this many trips, as in query q4_2
DAY_CLASS = f"CASE WHEN c.is_federal_holiday THEN {HOLIDAY} ELSE c.day_number - 1 END"
VIEWS = ["v_d2_segments", "v_d3_express_load", "v_d3_group_hours"]


def cube(frame, keys, sizes, value):
    """Place the sums in an array, with zero where a combination does not exist."""
    out = np.zeros(sizes)
    out[tuple(frame[key].to_numpy(int) for key in keys)] = frame[value]
    return out


def whole(array):
    """Round to whole numbers, which keeps the data file small."""
    return np.rint(array).astype(int).tolist()


def clean(frame):
    """Rows as lists, with null for missing values."""
    return json.loads(frame.to_json(orient="values", double_precision=4))


def days_by_hour(connection):
    """How many dates each month, day class and hour has. 02:00 on 12 March did not exist."""
    frame = connection.execute(f"""
        SELECT c.month - 1 AS month, {DAY_CLASS} AS day, r.hour, COUNT(DISTINCT r.date_key) AS days
        FROM bus_ridership AS r JOIN calendar AS c ON c.date_key = r.date_key
        GROUP BY ALL""").df()
    return whole(cube(frame, ["month", "day", "hour"], (12, 8, 24), "days"))


def demand(connection):
    """Riders by mode, borough and route type: once by hour, and once by date."""
    source = """
        (SELECT 'Bus' AS mode, b.borough, b.primary_route_type AS type, r.date_key, r.hour, r.ridership
         FROM bus_ridership AS r JOIN bus_routes AS b ON b.route_id = r.route_id
         UNION ALL
         SELECT 'Subway', s.borough, 'Subway', r.date_key, r.hour, r.ridership
         FROM subway_ridership AS r JOIN station_complexes AS s ON s.complex_id = r.complex_id
         WHERE s.mode = 'subway')"""
    hourly = connection.execute(f"""
        SELECT mode, borough, type, c.month - 1 AS month, {DAY_CLASS} AS day, t.hour,
               SUM(ridership) AS riders
        FROM {source} AS t JOIN calendar AS c ON c.date_key = t.date_key GROUP BY ALL""").df()
    daily = connection.execute(f"""
        SELECT mode, borough, type, dayofyear(c.date) - 1 AS date, SUM(ridership) AS riders
        FROM {source} AS t JOIN calendar AS c ON c.date_key = t.date_key GROUP BY ALL""").df()
    dates = dict(list(daily.groupby(["mode", "borough", "type"])))
    return [{"mode": key[0], "borough": key[1], "type": key[2],
             "hourly": whole(cube(rows, ["month", "day", "hour"], (12, 8, 24), "riders")),
             "daily": whole(cube(dates[key], ["date"], (365,), "riders"))}
            for key, rows in hourly.groupby(["mode", "borough", "type"])]


def places(connection):
    """Every route and station: riders by month and day type, and its weekday pattern."""
    out = []
    for kind, table, key, about, share, clusters in (
            ("Bus route", "bus_ridership", "route_id", "bus_routes", "bus_hourly_share", "bus_clusters"),
            ("Station", "subway_ridership", "complex_id", "station_complexes", "station_hourly_share",
             "station_clusters")):
        riders = connection.execute(f"""
            SELECT r.{key} AS id, c.month - 1 AS month,
                   list_position({DAY_TYPES}, c.day_type) - 1 AS day, SUM(r.ridership) AS riders
            FROM {table} AS r JOIN calendar AS c ON c.date_key = r.date_key GROUP BY ALL""").df()
        riders = dict(list(riders.groupby("id")))
        info = connection.execute(f"""
            SELECT a.*, k.cluster, s.* EXCLUDE ({key}, weekday_riders_per_day)
            FROM {about} AS a LEFT JOIN {share} AS s ON s.{key} = a.{key}
            LEFT JOIN {clusters} AS k ON k.{key} = a.{key} ORDER BY a.{key}""").df()
        hours = [f"hour_{hour}" for hour in range(24)]
        for row in info.itertuples():
            has_data = row.__getattribute__(key) in riders
            item = {"kind": kind, "id": getattr(row, key), "borough": row.borough,
                    "cluster": row.cluster if isinstance(row.cluster, str) else None,
                    "riders": whole(cube(riders[getattr(row, key)], ["month", "day"], (12, 3),
                                         "riders")) if has_data else None,
                    "share": [round(getattr(row, hour), 5) for hour in hours] if has_data else None}
            if kind == "Bus route":
                item |= {"name": row.route_id, "type": row.primary_route_type}
            else:
                item |= {"name": row.name, "type": "Tram" if row.mode == "tram" else "Subway",
                         "lat": row.latitude, "lon": row.longitude}
            out.append(item)
    return out


def speeds(connection):
    """Miles and minutes by borough, segment type, month and hour, Monday to Friday."""
    frame = connection.execute("""
        SELECT r.borough, g.route_type AS type, s.month - 1 AS month, s.hour,
               SUM(s.total_miles) AS miles, SUM(s.total_minutes) AS minutes
        FROM bus_segment_speeds AS s
        JOIN bus_segments AS g ON g.segment_id = s.segment_id
        JOIN bus_routes AS r ON r.route_id = g.route_id
        WHERE s.day_number <= 5 AND g.route_type NOT IN ('School', 'School Limited')
          AND NOT EXISTS (SELECT 1 FROM bus_stops AS x
                          WHERE x.stop_id IN (g.from_stop_id, g.to_stop_id) AND NOT x.has_location)
        GROUP BY ALL""").df()
    return [{"borough": borough, "type": kind,
             **{name: cube(rows, ["month", "hour"], (12, 24), name).round(1).tolist()
                for name in ("miles", "minutes")}}
            for (borough, kind), rows in frame.groupby(["borough", "type"])]


def segments(connection):
    """Every segment of v_d2_segments, with its weekday speed in each hour."""
    frame = connection.execute("SELECT * FROM v_d2_segments ORDER BY segment_id").df()
    by_hour = connection.execute(f"""
        SELECT segment_id, hour, SUM(total_miles) / (SUM(total_minutes) / 60) AS mph
        FROM bus_segment_speeds WHERE day_number <= 5
        GROUP BY ALL HAVING SUM(trips) >= {MIN_TRIPS}""").df()
    by_hour = by_hour.pivot(index="segment_id", columns="hour", values="mph").reindex(
        index=frame.segment_id, columns=range(24)).round(1)
    columns = ["route_id", "borough", "route_type", "direction", "from_stop", "to_stop",
               "from_latitude", "from_longitude", "to_latitude", "to_longitude", "peak_trips",
               "peak_miles", "peak_minutes", "baseline_minutes", "am_minutes",
               "am_baseline_minutes", "pm_minutes", "pm_baseline_minutes"]
    frame[columns[-6:]] = frame[columns[-6:]].round(1)
    return {"columns": columns + ["mph_by_hour"],
            "rows": [row + [mph] for row, mph in zip(clean(frame[columns]), clean(by_hour))]}


def tables():
    """The committed result tables, for the data explorer."""
    paths = sorted((OUTPUTS / "sql").glob("q*.csv")) + [
        OUTPUTS / "eda" / name for name in ("q9_sites.csv", "q9_hours.csv", "bus_unusual_days.csv")]
    out = {}
    for path in paths:
        frame = pd.read_csv(path, keep_default_na=False, na_values=[""])
        out[path.stem] = {"columns": list(frame.columns), "rows": clean(frame)}
    return out


def build():
    """Collect every table the web dashboard needs in one dictionary."""
    connection = connect()
    views = read_sql("export_views.sql")
    for name in VIEWS:
        connection.execute(views[name])
    load = connection.execute("SELECT * FROM v_d3_express_load").df()
    patterns = connection.execute("SELECT * FROM v_d3_group_hours ORDER BY ALL").df()
    q9 = pd.read_csv(OUTPUTS / "eda" / "q9_day_index.csv")
    return {
        "boroughs": BOROUGHS, "days": days_by_hour(connection), "demand": demand(connection),
        "places": places(connection), "speeds": speeds(connection), "segments": segments(connection),
        "load": {"columns": list(load.columns), "rows": clean(load)},
        "patterns": {"columns": list(patterns.columns), "rows": clean(patterns)},
        "q9": {"columns": list(q9.columns), "rows": clean(q9)}, "tables": tables()}


def main():
    """Write the data as a JavaScript file, so the page opens without a server."""
    text = json.dumps(build(), separators=(",", ":"), allow_nan=False)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(f"window.DATA={text};\n", "utf-8")
    print(f"Written: {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
