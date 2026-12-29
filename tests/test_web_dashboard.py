"""The data behind the web dashboard must give the recorded results. Run with: python -m pytest"""
import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PERIODS = {"Night": range(0, 5), "Early": range(5, 7), "AM peak": range(7, 9),
           "Midday": range(9, 14), "PM peak": range(14, 19), "Evening": range(19, 24)}


@pytest.fixture(scope="module")
def data():
    text = (ROOT / "web_dashboard" / "data.js").read_text("utf-8")
    return json.loads(text.removeprefix("window.DATA=").rstrip().removesuffix(";"))


def recorded(name):
    with open(ROOT / "outputs" / "sql" / f"{name}.csv", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def riders(data, mode, classes, hours=range(24)):
    return sum(group["hourly"][month][day][hour] for group in data["demand"]
               if group["mode"] == mode for month in range(12) for day in classes for hour in hours)


def test_riders_by_hour_and_day_match_q1(data):
    for row in recorded("q1_1_riders_by_hour_and_day"):
        day, hour = int(row["day_number"]) - 1, int(row["hour"])
        days = sum(month[day][hour] for month in data["days"])
        assert days == int(row["days"])
        assert riders(data, row["mode"], [day], [hour]) / days == pytest.approx(
            float(row["riders_per_hour"]), abs=0.06)


def test_dates_and_hours_hold_the_same_riders(data):
    for group in data["demand"]:
        assert sum(group["daily"]) == sum(sum(map(sum, month)) for month in group["hourly"])
    assert riders(data, "Bus", range(8)) == 398_414_042


def test_places_hold_every_rider(data):
    for kind, total in (("Bus route", 398_414_042), ("Station", 1_147_147_510)):
        assert sum(sum(map(sum, place["riders"])) for place in data["places"]
                   if place["kind"] == kind and place["riders"]) == total


def test_speeds_match_q4(data):
    for row in recorded("q4_1_speed_by_borough_and_period"):
        rows = [item for item in data["speeds"]
                if item["borough"] == row["borough"] and item["type"] != "Express"]
        total = {field: sum(item[field][month][hour] for item in rows for month in range(12)
                            for hour in PERIODS[row["time_period"][2:]]) for field in ("miles", "minutes")}
        assert total["miles"] / (total["minutes"] / 60) == pytest.approx(
            float(row["speed_mph"]), abs=0.006)


def test_speed_loss_matches_q5(data):
    column = data["segments"]["columns"].index
    for row in recorded("q5_1_loss_by_borough"):
        peak = row["peak"][:2].lower()
        rows = [item for item in data["segments"]["rows"] if item[column("borough")] == row["borough"]
                and item[column(f"{peak}_minutes")] is not None]
        assert len(rows) == int(row["segments"])
        spent = sum(item[column(f"{peak}_minutes")] for item in rows)
        usual = sum(item[column(f"{peak}_baseline_minutes")] for item in rows)
        assert 100 * (1 - usual / spent) == pytest.approx(float(row["percent_speed_lost"]), abs=0.06)


def test_express_load_matches_the_report(data):
    *_, load, trips = zip(*data["load"]["rows"])
    assert 100 * sum(load) / sum(trips) == pytest.approx(36.33, abs=0.01)
