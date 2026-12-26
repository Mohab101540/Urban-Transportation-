"""Checks the cleaning rules on small made-up examples. Run with: python -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from clean_bus import combine_split_speeds, flag_outliers, service_status  # noqa: E402
from common import PERIOD_BY_HOUR, QualityLog, build_calendar, fix_route  # noqa: E402


def speed_row(miles, minutes, trips, published=None):
    return {"route_id": "B1", "direction": "N", "route_type": "Local", "from_stop_id": 1,
            "to_stop_id": 2, "month": 1, "day_number": 1, "hour": 8, "miles": miles,
            "minutes": minutes, "trips": trips,
            "published_mph": published or miles / (minutes / 60)}


def test_only_padded_queens_routes_are_renamed():
    codes = pd.Series(["Q06", "Q6", "Q10", "Q100", "B06"])
    assert fix_route(codes).tolist() == ["Q6", "Q6", "Q10", "Q100", "B06"]


def test_split_rows_use_total_distance_over_total_time():
    # 3 trips at 10 mph and 1 trip at 5 mph over the same mile.
    out = combine_split_speeds(pd.DataFrame([speed_row(1, 6, 3), speed_row(1, 12, 1)]))
    assert len(out) == 1
    assert out.trips[0] == 4 and out.source_rows[0] == 2
    assert out.speed_mph[0] == pytest.approx(4 / (30 / 60))  # 8 mph, not the 8.75 average


def test_wrong_published_speed_is_flagged_and_recalculated():
    out = combine_split_speeds(pd.DataFrame([speed_row(1, 6, 3, published=12)]))
    assert out.is_speed_mismatch[0]
    assert out.speed_mph[0] == pytest.approx(10)


def test_outliers_are_judged_against_their_own_segment():
    speeds = pd.DataFrame({"segment_id": [1] * 4 + [2] * 3,
                           "speed_mph": [5, 5, 5, 16, 30, 30, 9]})
    assert flag_outliers(speeds).tolist() == [False, False, False, True, False, False, True]


def test_service_status_separates_kinds_of_zero():
    status = service_status(pd.Series([5, 0, 5, 0]), np.array([True, True, False, False]))
    assert status.tolist() == ["served", "no_riders", "riders_without_speed_data",
                               "no_service_seen"]


def test_calendar_and_periods_are_complete():
    calendar = build_calendar()
    assert len(calendar) == 365 and calendar.date_key.is_unique
    assert calendar.loc[calendar.date == "2023-07-04", "day_type"].item() == "Holiday"
    assert calendar.loc[calendar.date == "2023-01-01", "day_number"].item() == 7
    assert sorted(PERIOD_BY_HOUR) == list(range(24))


def test_failed_check_stops_the_run():
    with pytest.raises(SystemExit):
        QualityLog("test").check("riders", 100, 99)
