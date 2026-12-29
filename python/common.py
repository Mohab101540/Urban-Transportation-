"""Shared tools for every cleaning script.

Using the same definitions in all scripts keeps Python, SQL and Tableau consistent.
"""
import json
from pathlib import Path

import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Peak = hours carrying at least 1.5 times an even share (1/24) of bus riders on
# non-holiday weekdays. outputs/eda/bus_hourly_share.csv shows the measured shares.
PERIOD_HOURS = {"Night": range(0, 5), "Early": range(5, 7), "AM peak": range(7, 9),
                "Midday": range(9, 14), "PM peak": range(14, 19), "Evening": range(19, 24)}
PERIOD_BY_HOUR = {hour: name for name, hours in PERIOD_HOURS.items() for hour in hours}

# 02:00 on 12 March 2023 did not exist: clocks moved from 01:59 to 03:00.
SKIPPED_HOUR = pd.Timestamp("2023-03-12 02:00")


def raw_files(folder):
    """Return the raw files in a folder, or stop with a helpful message."""
    found = sorted((RAW / folder).glob("*.csv.gz"))
    if not found:
        raise SystemExit(f"No files in {RAW / folder}. Run download_data.py first.")
    return found


def fix_route(series):
    """Q06 in the ridership table is Q6 in the speed table."""
    return series.str.replace(r"^Q0(\d)$", r"Q\1", regex=True)


def build_calendar(year=2023):
    """One row per date, for the database date dimension."""
    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    holidays = USFederalHolidayCalendar().holidays(dates[0], dates[-1])
    calendar = pd.DataFrame({"date": dates})
    calendar["date_key"] = dates.strftime("%Y%m%d").astype("int32")
    calendar["month"] = dates.month.astype("int8")
    calendar["day_of_week"] = dates.day_name()
    calendar["day_number"] = (dates.day_of_week + 1).astype("int8")  # Monday = 1
    calendar["is_weekend"] = calendar.day_number >= 6
    calendar["is_federal_holiday"] = dates.isin(holidays)
    calendar["day_type"] = "Weekday"
    calendar.loc[calendar.is_weekend, "day_type"] = "Weekend"
    calendar.loc[calendar.is_federal_holiday, "day_type"] = "Holiday"
    return calendar


class QualityLog:
    """Record what cleaning changed, and stop if totals do not reconcile."""

    def __init__(self, name):
        """Start an empty record with the name used for its files."""
        self.name, self.tables, self.changes, self.checks = name, [], [], []

    def table(self, name, before_rows, before_columns, after_rows, after_columns):
        """Record the size of a table before and after cleaning."""
        self.tables.append({"table": name, "rows_before": int(before_rows),
                            "columns_before": before_columns, "rows_after": int(after_rows),
                            "columns_after": after_columns})

    def change(self, table, rule, action, rows, reason):
        """Record one cleaning rule, the number of rows it affected and the reason."""
        self.changes.append({"table": table, "rule": rule, "action": action,
                             "rows": int(rows), "reason": reason})

    def check(self, description, before, after, tolerance=0.0):
        """Compare a total before and after cleaning, and stop the program if it changed."""
        passed = bool(abs(before - after) <= tolerance * max(abs(before), 1))
        self.checks.append({"check": description, "before": float(before),
                            "after": float(after), "passed": passed})
        if not passed:
            raise SystemExit(f"FAILED: {description}: {before} became {after}")

    def save(self):
        """Write the record as JSON, and the list of changes as CSV."""
        folder = OUTPUTS / "cleaning"
        folder.mkdir(parents=True, exist_ok=True)
        content = {"tables": self.tables, "changes": self.changes, "checks": self.checks}
        (folder / f"{self.name}_quality.json").write_text(json.dumps(content, indent=2), "utf-8")
        pd.DataFrame(self.changes).to_csv(folder / f"{self.name}_changes.csv", index=False)


def save_processed(frame, name):
    """Save a cleaned table as Parquet, which keeps the data type of every column."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(PROCESSED / f"{name}.parquet", index=False)
    print(f"{name}: {len(frame):,} rows, {frame.shape[1]} columns", flush=True)
