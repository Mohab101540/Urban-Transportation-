"""Checks the Q3 ranking on a small made-up example. Run with: python -m pytest"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from eda_busiest import rank_by_riders  # noqa: E402


def test_ranking_uses_all_days_and_averages_use_calendar_days():
    calendar = pd.DataFrame({"date_key": [1, 2, 3, 4],
                             "day_type": ["Weekday", "Weekday", "Weekend", "Holiday"]})
    # B has no row on day 2, as a closed station would.
    rides = pd.DataFrame({"place": ["A", "A", "A", "A", "B", "B"], "date_key": [1, 2, 3, 4, 1, 3],
                          "ridership": [10, 20, 5, 25, 30, 110]})
    table = rank_by_riders(rides, "place", calendar)
    assert table.index.tolist() == ["B", "A"] and table["rank"].tolist() == [1, 2]
    assert table.riders_2023.to_dict() == {"B": 140, "A": 60}
    assert table.weekday_riders_per_day.to_dict() == {"B": 15, "A": 15}
    assert table.share.sum() == pytest.approx(1) and table.cumulative_share.iloc[-1] == pytest.approx(1)
