"""Explore subway demand and compare it with bus demand (Q1, Q2).

Reads data/processed/ and writes tables and charts to outputs/eda/.
Run clean_bus.py and clean_subway.py first.
Usage: python python/eda_subway_demand.py
"""
import json

import matplotlib.pyplot as plt
import pandas as pd

from bus_statistics import variance_explained
from common import PROCESSED, WEEKDAYS
from eda_bus import INK, MONTHS, OUT, SERIES, finish, load_rides

COLORS = {"Bus": SERIES["Local"], "Subway": SERIES["SBS"]}
PEAK = 1.5  # times an even share, the same rule as for buses


def city_total(rides, calendar):
    """Riders in the whole city for each date and hour.

    Stations are added up first. Averaging the station rows instead would give
    riders per station, and would ignore stations with missing hours.
    """
    hourly = rides.groupby(["date_key", "hour"], as_index=False).ridership.sum()
    return hourly.merge(calendar, on="date_key", validate="many_to_one")


def load_subway():
    """Subway riders of the whole city by date and hour, without the two tram stations."""
    stations = pd.read_parquet(PROCESSED / "station_complexes.parquet")
    rides = pd.read_parquet(PROCESSED / "subway_ridership.parquet",
                            columns=["complex_id", "date_key", "hour", "ridership"])
    trams = stations.complex_id[stations["mode"] == "tram"]
    is_tram = rides.complex_id.isin(trams)
    hourly = city_total(rides[~is_tram], pd.read_parquet(PROCESSED / "calendar.parquet"))
    if len(hourly) != 365 * 24 - 1:  # 02:00 on 12 March did not exist
        raise SystemExit("Some hours have no subway riders in the whole city")
    if hourly.ridership.sum() + rides.ridership[is_tram].sum() != rides.ridership.sum():
        raise SystemExit("Subway riders were lost")
    return hourly, int(rides.ridership[is_tram].sum())


def describe(hourly):
    """The same measures for one mode, so bus and subway can be compared."""
    normal = hourly[~hourly.is_federal_holiday]
    grid = normal.pivot_table(index="day_of_week", columns="hour", values="ridership",
                              aggfunc="mean").reindex(WEEKDAYS)
    weekday = normal[~normal.is_weekend].groupby("hour").ridership.sum()
    share = weekday / weekday.sum()
    daily = hourly.groupby(["date", "month", "day_of_week", "day_type"],
                           as_index=False).ridership.sum()
    weekdays = daily[daily.day_type == "Weekday"]
    monthly = daily.pivot_table(index="month", columns="day_type", values="ridership",
                                aggfunc="mean")[["Weekday", "Weekend"]]
    average = daily.groupby("day_type").ridership.mean()
    ratio = daily.ridership / daily.groupby("day_of_week").ridership.transform("median")
    slot = grid.stack().idxmax()
    result = {
        "riders": int(hourly.ridership.sum()),
        "average_riders_per_day": average.round().to_dict(),
        "weekend_percent_of_weekday": 100 * average.Weekend / average.Weekday,
        "busiest_slot": {"day": slot[0], "hour": int(slot[1]), "riders": grid.stack().max()},
        "busiest_weekend_hour": {day: int(grid.loc[day].idxmax()) for day in WEEKDAYS[5:]},
        "peak_hours": [int(h) for h in share.index[share * 24 >= PEAK]],
        "share_07_08": share[[7, 8]].sum(),
        "share_14_18": share[range(14, 19)].sum(),
        "share_00_04": share[range(5)].sum(),
        "weekday_mean_by_day": weekdays.groupby("day_of_week").ridership.mean().round()
        .reindex(WEEKDAYS[:5]).to_dict(),
        "highest_and_lowest_weekday_month": [MONTHS[monthly.Weekday.idxmax() - 1],
                                             MONTHS[monthly.Weekday.idxmin() - 1]],
        "variation_between_months": variance_explained(weekdays.ridership, weekdays.month),
        "variation_between_days_of_week": variance_explained(weekdays.ridership,
                                                             weekdays.day_of_week),
        "unusual_days": daily.assign(ratio=ratio.round(3), date=daily.date.astype(str))[
            (ratio < 0.75) | (ratio > 1.25)][["date", "day_type", "ratio"]].to_dict("records"),
    }
    return result, grid, share, monthly


def line_chart(x, table, labels, title, subtitle, name, ylabel, bottom):
    """Draw one line for buses and one for the subway."""
    figure, axis = plt.subplots(figsize=(9, 4))
    for mode, color in COLORS.items():
        axis.plot(x, table[mode], color=color, linewidth=2, marker="o", markersize=5,
                  markeredgecolor="white", label=mode)
    axis.set_ylim(bottom)
    axis.set_xticks(x, labels)
    axis.grid(axis="x", visible=False)
    axis.set_ylabel(ylabel)
    axis.legend(frameon=False, ncols=2, loc="lower right" if bottom else "upper left",
                labelcolor=INK)
    finish(figure, axis, title, subtitle, name)


def main():
    """Compare bus and subway demand by hour and month, and save the results."""
    subway, tram_riders = load_subway()
    results, grids, shares, months = {"tram_riders_left_out": tram_riders}, {}, {}, {}
    for mode, hourly in (("Bus", load_rides()), ("Subway", subway)):
        results[mode], grids[mode], shares[mode], months[mode] = describe(hourly)

    share = pd.DataFrame(shares) * 100
    weekday = pd.DataFrame({mode: table.Weekday for mode, table in months.items()})
    # Each month against the same mode's average month, because the subway is much larger.
    index = 100 * weekday / weekday.mean()
    results["month_correlation"] = index.corr().iloc[0, 1]

    grids["Subway"].round().to_csv(OUT / "subway_hour_by_day.csv")
    months["Subway"].round().to_csv(OUT / "subway_month_by_day_type.csv")
    share.round(2).to_csv(OUT / "bus_subway_hourly_share.csv")
    index.round(1).to_csv(OUT / "bus_subway_month_index.csv")
    line_chart(range(24), share, [f"{h:02d}" for h in range(24)],
               "Buses are busiest at 07:00, the subway at 17:00",
               "Percent of each mode's weekday riders by hour, 2023, federal holidays excluded",
               "bus_subway_hourly_share", "Percent of weekday riders", 0)
    line_chart(range(12), index, MONTHS, "Bus and subway demand change differently by month",
               "Average weekday riders per month, 100 = the mode's average month, 2023",
               "bus_subway_month_index", "Index (axis starts at 80)", 80)
    text = json.dumps(results, indent=2, default=float)
    (OUT / "subway_demand.json").write_text(text, "utf-8")
    print(text)
    print(share.round(2).T.to_string())
    print(pd.concat([index.round(1), months["Subway"].round()], axis=1).T.to_string())


if __name__ == "__main__":
    main()
