"""Descriptive statistics for bus demand and bus speed (section 17 of report_details).

Reads data/processed/ and writes outputs/eda/bus_statistics.json and one chart.
Usage: python python/bus_statistics.py
"""
import json

import matplotlib.pyplot as plt
import pandas as pd

from common import PROCESSED
from eda_bus import INK, OUT, SERIES, SOFT, finish, load_rides

AM, PM, LATE = [7, 8], [14, 15, 16, 17, 18], [21, 22, 23]
MIN_TRIPS = 250  # the same limit as the Q5 queries


def variance_explained(values, groups):
    """Eta squared: the share of the variation that lies between the groups."""
    between = (values.groupby(groups).transform("mean") - values.mean()) ** 2
    return float(between.sum() / ((values - values.mean()) ** 2).sum())


def demand(results):
    """Describe daily bus riders and what explains the difference between weekdays."""
    hourly = load_rides()
    daily = hourly.groupby(["date", "month", "day_of_week", "day_type"],
                           as_index=False).ridership.sum()
    results["daily_riders"] = {
        kind: {"days": len(x), "mean": x.mean(), "median": x.median(), "sd": x.std(),
               "cv_percent": 100 * x.std() / x.mean(), "min": int(x.min()), "max": int(x.max())}
        for kind, x in daily.groupby("day_type").ridership}
    weekdays = daily[daily.day_type == "Weekday"]
    results["weekday_mean_by_day"] = weekdays.groupby(
        "day_of_week").ridership.mean().round().sort_values().to_dict()
    results["variation_between_months"] = variance_explained(weekdays.ridership, weekdays.month)
    results["variation_between_days_of_week"] = variance_explained(
        weekdays.ridership, weekdays.day_of_week)
    in_peak = hourly.hour.isin(AM + PM)
    results["share_of_riders_in_peak_hours"] = {
        kind: float(hourly.ridership[in_peak & (hourly.day_type == kind)].sum()
                    / hourly.ridership[hourly.day_type == kind].sum())
        for kind in ("Weekday", "Weekend")}


def percent_lost(speeds, hours):
    """Percent of speed each segment loses in these hours, against its own late evening."""
    def total(chosen):
        """Speed of each segment over the chosen hours, if it has enough trips."""
        out = speeds[speeds.hour.isin(chosen)].groupby("segment_id")[
            ["trips", "total_miles", "total_minutes"]].sum()
        out = out[out.trips >= MIN_TRIPS]
        return out.total_miles / out.total_minutes
    return (100 * (1 - total(hours) / total(LATE))).dropna()


def speed(results):
    """Describe segment speeds and the speed lost at peak times, and draw the histogram."""
    segments = pd.read_parquet(PROCESSED / "bus_segments.parquet")
    stops = pd.read_parquet(PROCESSED / "bus_stops.parquet")
    unnamed = stops.stop_id[~stops.has_location]
    keep = segments[~segments.route_type.str.startswith("School")
                    & ~segments.from_stop_id.isin(unnamed) & ~segments.to_stop_id.isin(unnamed)]
    speeds = pd.read_parquet(PROCESSED / "bus_segment_speeds.parquet", columns=[
        "segment_id", "month", "day_number", "hour", "trips", "total_miles", "total_minutes"],
        filters=[("day_number", "<=", 5)])
    speeds = speeds[speeds.segment_id.isin(keep.segment_id)]

    def spread(values):
        """Mean and percentiles of a set of values."""
        q = values.quantile([0.1, 0.25, 0.5, 0.75, 0.9])
        return {"segments": len(values), "mean": values.mean(),
                **{f"p{int(k * 100)}": v for k, v in q.items()}}

    # Each segment is compared with its own late-evening speed.
    both = percent_lost(speeds, AM + PM)
    results["percent_speed_lost_per_segment"] = spread(both)
    paired = pd.concat([percent_lost(speeds, AM), percent_lost(speeds, PM)], axis=1,
                       keys=["am", "pm"]).dropna()
    results["am_and_pm_on_the_same_segments"] = {
        "segments": len(paired), "am_median": paired.am.median(), "pm_median": paired.pm.median(),
        "share_losing_more_in_pm": float((paired.pm > paired.am).mean()),
        "median_difference_points": (paired.pm - paired.am).median()}
    # Is the pattern the same in both halves of the year?
    halves = pd.concat([percent_lost(speeds[speeds.month <= 6], AM + PM),
                        percent_lost(speeds[speeds.month > 6], AM + PM)], axis=1,
                       keys=["first", "second"]).dropna()
    results["first_and_second_half_of_year"] = {
        "segments": len(halves), "first_median": halves["first"].median(),
        "second_median": halves["second"].median(),
        "rank_correlation": halves.rank().corr().iloc[0, 1]}

    whole = speeds.groupby("segment_id")[["trips", "total_miles", "total_minutes"]].sum()
    whole = whole[whole.trips >= MIN_TRIPS]
    mph = 60 * whole.total_miles / whole.total_minutes
    kind = keep.set_index("segment_id").route_type.reindex(mph.index)
    results["segment_speed_mph"] = {name: spread(x) for name, x in mph.groupby(kind)}

    figure, axis = plt.subplots(figsize=(9, 3.8))
    axis.hist(both.clip(-10, 60), bins=range(-10, 61, 2), color=SERIES["Local"],
              edgecolor="white", linewidth=1)
    axis.axvline(both.median(), color=INK, linewidth=1.5)
    axis.annotate(f"Median {both.median():.0f}%", (both.median(), axis.get_ylim()[1]),
                  xytext=(6, -12), textcoords="offset points", color=INK)
    axis.grid(axis="x", visible=False)
    axis.set_xlabel("Percent of speed lost at peak (values below -10 are shown at -10)")
    axis.set_ylabel("Street segments", color=SOFT)
    finish(figure, axis, "Almost every segment is slower at peak, typically by a quarter",
           "Weekday peak speed against the same segment at 21:00-23:59, 2023",
           "bus_speed_loss_distribution")


def main():
    """Calculate all statistics and save them as JSON."""
    results = {}
    demand(results)
    speed(results)
    text = json.dumps(results, indent=2, default=float)
    (OUT / "bus_statistics.json").write_text(text, "utf-8")
    print(text)


if __name__ == "__main__":
    main()
