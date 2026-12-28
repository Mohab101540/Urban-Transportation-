import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from dashboard_findings import busiest_hours


def test_busiest_hour_uses_weekdays_and_adds_route_types():
    rows = [("Bus", "Bronx", "Local", 1, 7, 30), ("Bus", "Bronx", "Express", 2, 7, 30),
            ("Bus", "Bronx", "Local", 1, 17, 40),
            ("Bus", "Bronx", "Local", 6, 17, 900),  # Saturday
            ("Bus", "Unknown", "Local", 1, 3, 5)]
    hourly = pd.DataFrame(rows, columns=["mode", "borough", "route_type", "day_number",
                                         "hour", "riders"])
    result = busiest_hours(hourly)
    assert list(result.index) == [("Bus", "Bronx")]
    assert result.iloc[0].to_list() == [7, 60.0, 40.0]
