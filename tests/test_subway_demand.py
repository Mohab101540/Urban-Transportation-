"""Check the rule for averaging subway riders on a small example."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from eda_subway_demand import city_total  # noqa: E402


def test_city_total_adds_stations_before_averaging():
    # Station B is closed on the second day, so it has no row.
    rides = pd.DataFrame({"complex_id": ["A", "B", "A"], "date_key": [1, 1, 2],
                          "hour": [8, 8, 8], "ridership": [100, 50, 100]})
    calendar = pd.DataFrame({"date_key": [1, 2]})
    city = city_total(rides, calendar)
    assert list(city.ridership) == [150, 100]
    assert city.ridership.mean() == 125  # not 83.3, the average of the station rows
