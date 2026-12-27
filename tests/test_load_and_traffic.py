"""Checks the Q6-Q9 logic on small made-up data. Run with: python -m pytest"""
import sys
from pathlib import Path

import duckdb
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from run_q1_q3 import read_sql  # noqa: E402
from traffic_and_speed import hourly_pairs, link_by_site, match_segments, short_name  # noqa: E402

QUERIES = read_sql("q6_q7.sql")


def run(query, **tables):
    connection = duckdb.connect()
    for name, frame in tables.items():
        connection.register(name, frame)
    return connection.execute(QUERIES[query]).df()


def express(rows):
    frame = pd.DataFrame(rows, columns=["route_id", "direction", "hour", "load_percentage", "trips_measured"])
    return frame.assign(day_type="Weekday", week_start_key=20230403)


def test_load_is_weighted_by_trips():
    load = express([("X1", "N", 7, 0.2, 90), ("X1", "N", 8, 1.0, 10)])
    routes = pd.DataFrame({"route_id": ["X1"], "borough": ["Other"]})
    row = run("q7_1_fullest_and_emptiest_routes", express_load=load, bus_routes=routes).iloc[0]
    assert row.load_percent == 28  # the plain average would be 60
    assert row.borough == "Staten Island"


def test_one_full_bus_is_not_the_fullest_hour():
    load = express([("X1", "N", 7, 0.4, 50), ("X1", "N", 13, 1.0, 1), ("X1", "N", 9, 0.1, 30)])
    row = run("q7_2_fullest_and_emptiest_hour", express_load=load).iloc[0]
    assert (row.fullest_hour, row.fullest_percent, row.emptiest_hour) == (7, 40, 9)


def test_busy_and_slow_uses_the_medians_of_the_same_type():
    names = ["A", "B", "C", "E"]
    tables = {
        "calendar": pd.DataFrame({"day_number": [1]}),
        "bus_routes": pd.DataFrame({"route_id": names, "borough": "Bronx",
                                    "primary_route_type": ["Local", "Local", "Local", "Express"]}),
        "bus_route_profile": pd.DataFrame({"route_id": names, "day_number": 1, "riders": [300, 200, 100, 900]}),
        # Route A has two segments. Its riders must still be counted once.
        "bus_segments": pd.DataFrame({"segment_id": range(5), "route_id": ["A", "A", "B", "C", "E"]}),
        "bus_segment_speeds": pd.DataFrame({"segment_id": range(5), "day_number": 1,
                                            "total_miles": [2.5, 2.5, 7, 9, 30], "total_minutes": [30, 30, 60, 60, 60]})}
    result = run("q6_1_busy_and_slow_routes", **tables).set_index("route_id")
    assert result.riders_per_day["A"] == 300 and result.speed_mph["A"] == 5
    assert result.quadrant.to_dict() == {"A": "Busy and slow", "B": "Quiet and quick",
                                         "C": "Quiet and quick", "E": "Quiet and quick"}


@pytest.mark.parametrize("published, stop", [
    ("EAST 116 STREET", "E 116 ST"), ("FLATBUSH AVENUE", "FLATBUSH AV"), ("CENTRAL PARK WEST", "CENTRAL PK W")])
def test_two_spellings_become_one_name(published, stop):
    assert short_name(published) == short_name(stop)


def test_segment_must_pass_the_counter_on_its_street_and_in_its_direction():
    stops = pd.DataFrame({
        "stop_id": [1, 2, 3, 4], "latitude": [40.70, 40.71, 40.72, 40.70], "longitude": [-73.90, -73.90, -73.90, -73.91],
        "stop_name": ["3 AV/E 1 ST", "E 9 ST/3 AV", "3 AV/E 20 ST", "2 AV/E 1 ST"]})
    segments = pd.DataFrame({
        "segment_id": [10, 11, 12, 13], "route_type": "Local",
        "from_stop_id": [1, 2, 2, 4], "to_stop_id": [2, 1, 3, 2]})  # fits, opposite way, further on, other street
    sites = pd.DataFrame({"site_id": ["5-N"], "street": ["3 AVENUE"], "direction": ["N"],
                          "latitude": [40.705], "longitude": [-73.90]})
    assert match_segments(sites, segments, stops).segment_id.tolist() == [10]
    # A counter for the turning lane on the same block fits less well, so it gets no segment.
    sites = pd.concat([sites, sites.assign(site_id="5-E", direction="E")])
    sites.loc[:, "longitude"] = [-73.90, -73.90]
    assert match_segments(sites, segments, stops).site_id.tolist() == ["5-N"]


def test_volume_is_averaged_over_days_and_speed_uses_the_same_month():
    counts = pd.DataFrame({"site_id": "5-N", "month": 4, "date_key": [1, 1, 2, 2], "hour": 8, "volume": [10, 20, 30, 40]})
    speeds = pd.DataFrame({"segment_id": 10, "month": [4, 5, 4], "day_number": [1, 1, 6], "hour": 8, "trips": 30,
                           "total_miles": [5.0, 50, 50], "total_minutes": [60.0, 60, 60]})
    row = hourly_pairs(counts, pd.DataFrame({"site_id": ["5-N"], "segment_id": [10]}), speeds).iloc[0]
    assert (row.vehicles, row.mph) == (50, 5)  # (30 + 70) / 2, without May and Saturday


def test_more_vehicles_and_slower_buses_give_a_negative_link():
    pairs = pd.DataFrame({"site_id": "5-N", "hour": [7, 8, 9], "vehicles": [10, 20, 30], "mph": [9, 8, 7]})
    assert link_by_site(pairs, range(24), 3)["5-N"] == pytest.approx(-1)
    assert link_by_site(pairs, range(24), 4).empty
