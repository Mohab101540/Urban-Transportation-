"""Checks the subway cleaning rules on small made-up examples. Run with: python -m pytest"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from clean_subway import (BOROUGHS, GAP_LIMIT, fix_negative_transfers, hourly_share,  # noqa: E402
                          missing_hours, usual_riders)
from common import SKIPPED_HOUR  # noqa: E402
from subway_statistics import compare_with_own_median  # noqa: E402


def grid(hours, **missing):
    """One column per station, False at the listed positions."""
    return pd.DataFrame({name: [i not in gone for i in range(len(hours))]
                         for name, gone in missing.items()}, index=hours)


def weekday_rows(riders_by_day):
    """One station. Each day is a list of 24 values, None where the row is missing."""
    return pd.DataFrame([{"complex_id": "1", "hour": hour, "ridership": riders}
                         for day in riders_by_day for hour, riders in enumerate(day)
                         if riders is not None])


def test_only_whole_gaps_within_the_limit_are_filled():
    hours = pd.date_range("2023-05-08", periods=24, freq="h")
    gaps = missing_hours(grid(hours, short=range(2, 8), long=range(2, 9)))
    lengths = gaps.groupby("complex_id").gap_hours.unique().str[0]
    assert lengths.to_dict() == {"short": 6, "long": 7}
    # The long gap must not be filled for its first six hours either.
    assert set(gaps.complex_id[gaps.gap_hours <= GAP_LIMIT]) == {"short"}


def test_two_gaps_split_by_one_hour_are_measured_separately():
    hours = pd.date_range("2023-05-08", periods=10, freq="h")
    gaps = missing_hours(grid(hours, a=[0, 1, 3, 9]))
    assert gaps.gap_hours.tolist() == [2, 2, 1, 1]


def test_the_hour_that_did_not_exist_is_not_part_of_a_gap():
    hours = pd.date_range("2023-03-12", periods=6, freq="h")
    hours = hours[hours != SKIPPED_HOUR]
    gaps = missing_hours(grid(hours, a=[1, 2]))  # 01:00 and 03:00
    assert gaps.gap_hours.tolist() == [2, 2]
    assert SKIPPED_HOUR not in set(gaps.timestamp)


def test_negative_transfers_become_zero():
    assert fix_negative_transfers(pd.Series([-9, 0, 3])).tolist() == [0, 0, 3]


def test_a_closed_day_does_not_lower_the_average():
    open_day, closed_day = [10] * 24, [None] * 23 + [10]
    share = hourly_share(weekday_rows([open_day, closed_day]))
    assert share.weekday_riders_per_day["1"] == pytest.approx(240)


def test_a_filled_zero_lowers_the_average_and_shares_add_to_one():
    share = hourly_share(weekday_rows([[10] * 24, [0] + [10] * 23]))
    assert share.weekday_riders_per_day["1"] == pytest.approx(235)
    assert share.hour_0["1"] == pytest.approx(5 / 235)
    assert share.filter(like="hour_").sum(axis=1)["1"] == pytest.approx(1)


def test_a_station_with_no_data_for_an_hour_stops_the_run():
    with pytest.raises(SystemExit):
        hourly_share(weekday_rows([[None] + [10] * 23]))


def test_usual_riders_compares_the_same_weekday_and_hour():
    times = pd.to_datetime(["2023-05-01 08:00", "2023-05-08 08:00", "2023-05-02 08:00"])
    frame = pd.DataFrame({"complex_id": "1", "timestamp": times, "ridership": [10, 20, 900]})
    gap = pd.DataFrame({"complex_id": ["1"], "timestamp": pd.to_datetime(["2023-05-15 08:00"])})
    assert usual_riders(frame, gap).tolist() == [15]


def test_borough_names_match_the_bus_tables():
    assert set(BOROUGHS.values()) == {"Manhattan", "Bronx", "Brooklyn", "Queens", "Staten Island"}


def test_outliers_are_judged_against_the_same_station_weekday_and_hour():
    rows = pd.DataFrame({"complex_id": ["1"] * 5 + ["2"] * 5, "day_number": 1, "hour": 8,
                         "ridership": [200, 200, 200, 601, 66, 5, 5, 5, 50, 1]})
    high, low, _ = compare_with_own_median(rows)
    assert high.tolist() == [False, False, False, True] + [False] * 6
    assert low.tolist() == [False] * 4 + [True] + [False] * 5  # station 2 is too quiet to judge
