"""Runs two of the Q1-Q3 queries on a small made-up city. Run with: python -m pytest"""
import sys
from pathlib import Path

import duckdb
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from run_q1_q3 import VIEW_KEYS, read_sql, same_result  # noqa: E402


@pytest.fixture
def city():
    connection = duckdb.connect()
    connection.execute("""
        CREATE TABLE calendar AS SELECT * FROM (VALUES
            (1, 1, 'Monday', false), (2, 1, 'Monday', false), (3, 1, 'Monday', true)
        ) AS t(date_key, day_number, day_of_week, is_federal_holiday);
        CREATE TABLE station_complexes AS SELECT * FROM (VALUES
            ('A', 'subway'), ('B', 'subway'), ('T', 'tram')) AS t(complex_id, mode);
        -- Station B has no row on date 2, as a closed station would.
        CREATE TABLE subway_ridership AS SELECT * FROM (VALUES
            ('A', 1, 8, 10), ('A', 2, 8, 20), ('A', 3, 8, 900), ('B', 1, 8, 30), ('T', 1, 8, 500)
        ) AS t(complex_id, date_key, hour, ridership);
        CREATE TABLE bus_ridership AS SELECT * FROM (VALUES
            ('X', 1, 8, 50), ('Y', 1, 8, 30), ('Z', 1, 8, 20)
        ) AS t(route_id, date_key, hour, ridership)""")
    return connection


def test_average_is_for_the_city_without_holidays_and_trams(city):
    result = city.execute(read_sql("q1_q3.sql")["q1_1_riders_by_hour_and_day"]).df()
    subway = result[result["mode"] == "Subway"].iloc[0]
    assert subway.days == 2 and subway.riders_per_hour == 30  # (10 + 30 + 20) / 2, not 20 per row


def test_places_carrying_exactly_half_are_not_counted_twice(city):
    result = city.execute(read_sql("q1_q3.sql")["q3_3_places_carrying_half"]).df().set_index("kind")
    assert result.places_for_half.to_dict() == {"Bus routes": 1, "Stations": 1}


def test_every_export_view_has_a_key_to_check():
    assert set(read_sql("export_views.sql")) == set(VIEW_KEYS)


def test_comparison_accepts_rounding_and_order_but_no_real_difference():
    first = pd.DataFrame({"route_id": ["M15", "M15+"], "riders": [10, 20], "speed": [5.25, None]})
    other_order = first.iloc[::-1].reset_index(drop=True)
    assert same_result(first, other_order, ["route_id"]) and not same_result(first, other_order)
    assert same_result(first, first.assign(speed=[5.26, None]))
    assert not same_result(first, first.assign(speed=[5.28, None]))
    assert not same_result(first, first.assign(speed=[5.25, 0]))
    assert not same_result(first, first.assign(riders=[10, 21]))
    assert not same_result(first, first.head(1))


def test_tableau_formulas_for_q9_rebuild_the_published_curve():
    """The same steps as in documentation/dashboard2_steps.md, step 9."""
    eda = Path(__file__).resolve().parents[1] / "outputs" / "eda"
    rows = pd.read_csv(eda / "q9_hours.csv")
    rows = rows[rows.groupby("site_id").hour.transform("size") == 24]
    daytime = rows[rows.hour.between(7, 19)].groupby("site_id")[["vehicles", "mph"]].mean()
    index = 100 * rows.set_index(["site_id", "hour"])[["vehicles", "mph"]].div(daytime, level="site_id")
    published = pd.read_csv(eda / "q9_day_index.csv", index_col="hour")
    assert rows.site_id.nunique() == 14
    assert (index.groupby("hour").median() - published).abs().max().max() < 0.1
