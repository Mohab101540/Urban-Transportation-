"""Describe the cleaned subway data: outliers, closures and averages.

Reads data/processed/ and writes outputs/eda/subway_statistics.json.
Usage: python python/subway_statistics.py
"""
import json

import pandas as pd

from common import OUTPUTS, PROCESSED
from eda_subway_demand import load_subway

OUTLIER_RATIO = 3   # flag hours 3x above or below the station's own median
MIN_USUAL = 100     # riders: small counts triple by chance, so quiet hours are not judged


def compare_with_own_median(rows):
    """Return (unusually high, unusually low) against the same station, weekday and hour."""
    usual = rows.groupby(["complex_id", "day_number", "hour"]).ridership.transform("median")
    judged = usual >= MIN_USUAL
    return (judged & (rows.ridership > OUTLIER_RATIO * usual),
            judged & (rows.ridership < usual / OUTLIER_RATIO), usual)


def outliers(rows, names):
    """Compare the standard outlier rules with our own, and test the effect of removal."""
    riders = rows.ridership
    high, low, usual = compare_with_own_median(rows)
    # The z-score and IQR compare every station with the whole city.
    first, third = riders.quantile([0.25, 0.75])
    spread = third - first
    rules = {"z_score_3": (riders - riders.mean()).abs() > 3 * riders.std(),
             "iqr_1.5": (riders > third + 1.5 * spread) | (riders < first - 1.5 * spread),
             "iqr_3": (riders > third + 3 * spread) | (riders < first - 3 * spread),
             "own_median_3x": high | low}
    totals = riders.groupby(rows.complex_id).sum()
    busiest = totals.nlargest(round(len(totals) / 10)).index
    result = {"rows_tested": len(rows), "busiest_tenth_stations": len(busiest), "rules": {
        name: {"rows": int(flag.sum()),
               "share_at_busiest_tenth_of_stations": float(rows.complex_id[flag].isin(busiest).mean()),
               "unusually_low_rows": int((flag & low).sum())} for name, flag in rules.items()}}
    result |= {"high_rows": int(high.sum()), "low_rows": int(low.sum()),
               "rows_judged": int((usual >= MIN_USUAL).sum()),
               "share_of_low_rows_on_holidays": float((rows.day_type[low] == "Holiday").mean()),
               "dates_with_most_low_rows": rows[low].date_key.value_counts().head(5).to_dict()}
    top = rows[high].assign(usual=usual).nlargest(10, "ridership")
    result["largest_high_rows"] = top.assign(name=top.complex_id.map(names))[
        ["name", "date_key", "hour", "ridership", "usual"]].to_dict("records")
    # Would the results change if the outliers were removed?
    kept = rows[~(high | low)]
    change = kept.groupby("hour").ridership.mean() / rows.groupby("hour").ridership.mean() - 1
    result["largest_hourly_average_change_if_removed_pct"] = float(change.abs().max() * 100)
    result["top_20_stations_same_if_removed"] = set(totals.nlargest(20).index) == set(
        kept.groupby("complex_id").ridership.sum().nlargest(20).index)
    return result


def closures(rides, calendar):
    """Hours left missing by the cleaning, because the gap was longer than 6 hours."""
    days = calendar.groupby("is_weekend").size()
    stations = rides.complex_id.nunique()
    expected = days * 24 * stations
    expected[True] -= stations  # 02:00 on 12 March, a Sunday, did not exist
    missing = expected - rides.groupby("is_weekend").size()
    return {"left_missing": int(missing.sum()),
            "share_on_weekends": float(missing[True] / missing.sum()),
            "weekend_share_of_days": float(days[True] / days.sum()),
            "missing_pct_weekday": float(missing[False] / expected[False] * 100),
            "missing_pct_weekend": float(missing[True] / expected[True] * 100)}


def averages(rides, calendar, share, names):
    """Two ways to average weekday riders, and two stations with opposite patterns."""
    weekday = rides[rides.day_type == "Weekday"]
    days = int((calendar.day_type == "Weekday").sum())
    every_day = weekday.groupby("complex_id").ridership.sum() / days
    ours = share.weekday_riders_per_day
    gap = (every_day / ours - 1) * 100
    most = gap.idxmin()
    large = share.loc[ours.nlargest(50).index]

    def describe(station):
        """Riders and two hourly shares of one station."""
        row = share.loc[station]
        return {"name": names[station], "weekday_riders": float(row.weekday_riders_per_day),
                "share_08": float(row.hour_8), "share_17": float(row.hour_17)}
    return {"weekdays": days, "citywide_riders_per_weekday": float(every_day.sum()),
            "most_affected_station": {
                "name": names[most], "dividing_by_every_weekday": float(every_day[most]),
                "averaging_hours_with_a_row": float(ours[most]), "difference_pct": float(gap[most])},
            "largest_08_share_in_top_50": describe(large.hour_8.idxmax()),
            "largest_17_share_in_top_50": describe(large.hour_17.idxmax())}


def daily_demand():
    """Riders per day in the whole city, without the trams, as in eda_subway_demand.py."""
    hourly, _ = load_subway()
    daily = hourly.groupby(["date_key", "day_type"], as_index=False).ridership.sum()
    return {kind: {"days": len(x), "mean": x.mean(), "median": x.median(), "sd": x.std(),
                   "cv_percent": 100 * x.std() / x.mean(), "min": int(x.min()),
                   "min_date": int(daily.date_key[x.idxmin()]), "max": int(x.max())}
            for kind, x in daily.groupby("day_type").ridership}


def main():
    """Calculate all subway statistics and save them as JSON."""
    calendar = pd.read_parquet(PROCESSED / "calendar.parquet")
    rides = pd.read_parquet(PROCESSED / "subway_ridership.parquet").merge(
        calendar[["date_key", "day_number", "day_type", "is_weekend"]], on="date_key",
        validate="many_to_one")
    names = pd.read_parquet(PROCESSED / "station_complexes.parquet").set_index("complex_id").name
    share = pd.read_parquet(PROCESSED / "station_hourly_share.parquet").set_index("complex_id")
    totals = rides.groupby("complex_id").ridership.sum()
    peak = rides.loc[rides.ridership.idxmax()]
    same_slot = (rides[["complex_id", "day_number", "hour"]]
                 == peak[["complex_id", "day_number", "hour"]]).all(axis=1)
    results = {
        "daily_riders_without_trams": daily_demand(),
        "riders_in_one_station_hour": {
            "median": float(rides.ridership[~rides.is_filled].median()),
            "highest": int(peak.ridership), "highest_at": names[peak.complex_id],
            "highest_date": int(peak.date_key), "highest_hour": int(peak.hour),
            "usual_at_that_hour": float(rides.ridership[same_slot].median())},
        "rows_with_more_transfers_than_riders": int((rides.transfers > rides.ridership).sum()),
        "busiest_station": {"name": names[totals.idxmax()], "riders": int(totals.max())},
        "quietest_station": {"name": names[totals.idxmin()], "riders": int(totals.min())},
        "outliers": outliers(rides[~rides.is_filled].reset_index(drop=True), names),
        "closures": closures(rides, calendar),
        "averages": averages(rides, calendar, share, names)}
    text = json.dumps(results, indent=2, default=float)
    (OUTPUTS / "eda" / "subway_statistics.json").write_text(text, "utf-8")
    print(text)


if __name__ == "__main__":
    main()
