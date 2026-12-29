"""Q9: at counted streets, do traffic volume and bus speed move together through the day?

Each counting site is paired with the bus segments that pass it. The hourly volume is then
compared with the bus speed of the same hour, inside one site at a time.
Results go to outputs/eda/.
Usage: python python/traffic_and_speed.py
"""
import json
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import OUTPUTS, PROCESSED
from eda_bus import INK, OUT, SERIES, SOFT, finish

NEAR_METRES = 100
MIN_TRIPS = 20
DAY = range(7, 20)  # 07:00 to 19:59
ALIASES = {"STREET": "ST", "AVENUE": "AV", "AVE": "AV", "BOULEVARD": "BL", "BLVD": "BL", "ROAD": "RD",
           "PARKWAY": "PKWY", "PARK": "PK", "PLACE": "PL", "DRIVE": "DR", "HIGHWAY": "HWY", "HY": "HWY",
           "EAST": "E", "WEST": "W", "NORTH": "N", "SOUTH": "S"}
HEADING = {"N": 0, "E": 90, "S": 180, "W": 270}


def short_name(street):
    """EAST 116 STREET and E 116 ST must become the same text."""
    words = re.sub(r"[^A-Z0-9 ]", " ", str(street).upper()).split()
    return " ".join(ALIASES.get(word, word) for word in words)


def stop_streets(stop_name):
    """A stop is named after two streets, such as 1 AV/E 116 ST."""
    return {short_name(part) for part in re.split(r"[/\\]", str(stop_name))}


def match_segments(sites, segments, stops):
    """Pair each counting site with the bus segments that pass it on the same street.

    Both stops must be on the counted street, the counter must lie between them, and the bus
    must travel in the counted direction.
    """
    stops = stops.dropna(subset=["latitude"]).set_index("stop_id")
    stops = stops.assign(streets=stops.stop_name.map(stop_streets))
    ends = segments[~segments.route_type.isin(["School", "School Limited", "Express"])]
    for end in ("from", "to"):
        ends = ends.join(stops[["latitude", "longitude", "streets"]].add_prefix(f"{end}_"),
                         on=f"{end}_stop_id", how="inner")
    pairs = []
    for site in sites.itertuples():
        name = short_name(site.street)
        same = ends[[name in a and name in b for a, b in zip(ends.from_streets, ends.to_streets)]]
        metres = 111_320 * np.array([np.cos(np.radians(site.latitude)), 1])
        here = np.array([site.longitude, site.latitude])
        start = (same[["from_longitude", "from_latitude"]].to_numpy(float) - here) * metres
        line = (same[["to_longitude", "to_latitude"]].to_numpy(float) - here) * metres - start
        length = np.hypot(*line.T)
        along = -(start * line).sum(axis=1) / length**2  # 0 at the first stop, 1 at the second
        away = np.hypot(*(start + along[:, None] * line).T)
        angle = np.degrees(np.arctan2(line[:, 0], line[:, 1])) - HEADING[site.direction]
        turned = np.abs((angle + 180) % 360 - 180)
        keep = (along >= 0) & (along <= 1) & (away <= NEAR_METRES) & (turned < 90)
        pairs.append(pd.DataFrame({"site_id": site.site_id, "segment_id": same.segment_id[keep],
                                   "metres_from_line": away[keep].round(1), "degrees": turned[keep].round()}))
    pairs = pd.concat(pairs, ignore_index=True)
    # Two counters on one block can both be within 90 degrees. Only the closest one fits the bus.
    pairs["block"] = pairs.site_id.str.rsplit("-", n=1).str[0]
    closest = pairs.groupby(["block", "segment_id"]).degrees.transform("min")
    return pairs[pairs.degrees == closest].drop(columns="block").reset_index(drop=True)


def usable_weekdays(counts, calendar, uncertain):
    """Complete weekdays from one working recorder, without the days of a doubtful clock."""
    rows = counts[counts.is_complete_day & ~counts.is_all_zero_day & ~counts.is_paired_series]
    rows = rows.merge(calendar[["date_key", "month", "day_type"]], on="date_key")
    doubtful = {(site, date) for site, dates in uncertain.items() for date in dates}
    clean = np.array([pair not in doubtful for pair in zip(rows.site_id, rows.date_key)])
    return rows[clean & (rows.day_type == "Weekday")]


def hourly_pairs(counts, matches, speeds, min_trips=MIN_TRIPS):
    """One row per site and hour: average vehicles, and bus speed in the months of the count."""
    volume = (counts.groupby(["site_id", "date_key", "hour"]).volume.sum()
              .groupby(["site_id", "hour"]).mean().rename("vehicles").reset_index())
    months = counts[["site_id", "month"]].drop_duplicates()
    buses = (matches[["site_id", "segment_id"]].merge(months, on="site_id")
             .merge(speeds[speeds.day_number <= 5], on=["segment_id", "month"])
             .groupby(["site_id", "hour"], as_index=False)[["trips", "total_miles", "total_minutes"]].sum())
    buses["mph"] = 60 * buses.total_miles / buses.total_minutes
    pairs = volume.merge(buses[["site_id", "hour", "trips", "total_miles", "total_minutes", "mph"]], on=["site_id", "hour"])
    return pairs[pairs.trips >= min_trips]


def link_by_site(pairs, hours, min_hours):
    """Rank correlation of vehicles and speed inside each site. -1: more vehicles, slower buses."""
    rows = pairs[pairs.hour.isin(hours)]
    rows = rows[rows.groupby("site_id").hour.transform("size") >= min_hours]
    return rows.groupby("site_id")[["vehicles", "mph"]].apply(
        lambda site: site.vehicles.corr(site.mph, method="spearman"))


def summary(link):
    """Summarise the correlations of all sites."""
    return {"sites": int(link.notna().sum()), "median": round(link.median(), 2),
            "lowest": round(link.min(), 2), "highest": round(link.max(), 2),
            "negative": int((link < 0).sum()), "below_-0.5": int((link < -0.5).sum()),
            "above_0.5": int((link > 0.5).sum())}


def draw_sites(table):
    """Draw the correlation of each site, for all hours and for daytime."""
    table = table.sort_values("daytime", ascending=False)
    figure, axis = plt.subplots(figsize=(9, 6.5))
    rows = np.arange(len(table))
    axis.axvline(0, color=INK, linewidth=0.8)
    axis.hlines(rows, table.all_hours, table.daytime, color="#d5d5d5", linewidth=1.5, zorder=1)
    axis.scatter(table.all_hours, rows, s=34, facecolor="white", edgecolor="#8a8a8a", label="All hours", zorder=2)
    axis.scatter(table.daytime, rows, s=42, color=SERIES["Local"], label="07:00 to 19:59 only", zorder=3)
    axis.set_yticks(rows, [f"{row.street.title()} {row.Index.split('-')[1]}, at {row.from_street.title()}"
                           for row in table.itertuples()])
    axis.set_xlim(-1.05, 1.05)
    axis.set_xlabel("Rank correlation of vehicles and bus speed. Left: more vehicles, slower buses")
    axis.legend(frameon=False, loc="upper right", labelcolor=INK)
    finish(figure, axis, "Over the whole day the link is clear, in daytime it depends on the street",
           f"{len(table)} counting sites with a matching bus segment, weekdays 2023", "q9_sites")


def draw_day(pairs, sites):
    """Every site counts the same: its own daytime average is 100."""
    rows = pairs[pairs.site_id.isin(sites)]
    whole = rows.groupby("site_id").hour.transform("size") == 24
    rows = rows[whole]
    base = rows[rows.hour.isin(DAY)].groupby("site_id")[["vehicles", "mph"]].mean()
    index = 100 * rows.set_index(["site_id", "hour"])[["vehicles", "mph"]].div(base, level="site_id")
    line = index.groupby("hour").median()
    figure, axis = plt.subplots(figsize=(9, 4))
    for column, name, color in (("vehicles", "Vehicles", SERIES["SBS"]), ("mph", "Bus speed", SERIES["Local"])):
        axis.plot(line.index, line[column], color=color, linewidth=2)
        axis.annotate(name, (23, line[column].iloc[-1]), (6, 0), textcoords="offset points",
                      va="center", color=INK)
    axis.set_xticks(range(0, 24, 3), [f"{hour:02d}:00" for hour in range(0, 24, 3)])
    axis.set_ylim(0)
    axis.set_ylabel("Daytime average of the site = 100", color=SOFT)
    finish(figure, axis, "Buses are fastest at night, when the fewest vehicles are counted",
           f"Median of the {rows.site_id.nunique()} matched sites with at least {MIN_TRIPS} bus trips in every hour, weekdays 2023",
           "q9_day")
    return line.round(1), int(rows.site_id.nunique())


def main():
    """Match sites with bus segments, compare vehicles with speed and test the choices."""
    sites, segments, stops, counts, calendar, speeds = (
        pd.read_parquet(PROCESSED / f"{name}.parquet") for name in (
            "count_sites", "bus_segments", "bus_stops", "traffic_counts", "calendar", "bus_segment_speeds"))
    cleaning = json.loads((OUTPUTS / "cleaning" / "capacity_traffic_results.json").read_text("utf-8"))
    counts = usable_weekdays(counts, calendar, cleaning["traffic"]["uncertain_clock_days"])
    matches = match_segments(sites, segments, stops)
    matches = matches[matches.site_id.isin(counts.site_id)]
    pairs = hourly_pairs(counts, matches, speeds)

    table = pd.DataFrame({"all_hours": link_by_site(pairs, range(24), 18),
                          "daytime": link_by_site(pairs, DAY, len(DAY))}).dropna(subset=["daytime"])
    names = sites.set_index("site_id")[["street", "from_street", "borough"]]
    lines = matches.merge(segments[["segment_id", "route_id"]], on="segment_id")
    table = names.join(table, how="right").assign(
        routes=lines.groupby("site_id").route_id.agg(lambda r: " ".join(sorted(set(r)))),
        days=counts.groupby("site_id").date_key.nunique())
    day = pairs[pairs.hour.isin(DAY) & pairs.site_id.isin(table.index)]
    table["busiest_hour"] = day.loc[day.groupby("site_id").vehicles.idxmax()].set_index("site_id").hour
    table["slowest_hour"] = day.loc[day.groupby("site_id").mph.idxmin()].set_index("site_id").hour
    # Compare speed in the three busiest and three quietest daytime hours.
    ends = {}
    for site, rows in day.sort_values(["vehicles", "hour"]).groupby("site_id"):
        ends[site] = 100 * (rows.mph.tail(3).mean() / rows.mph.head(3).mean() - 1)
    table["percent_speed_in_busiest_3_hours"] = pd.Series(ends)

    curve, whole_sites = draw_day(pairs, table.index)
    draw_sites(table)
    table.round(2).to_csv(OUT / "q9_sites.csv", index_label="site_id")
    # Dashboard 2 reads this file. Distance and time let Tableau combine hours correctly.
    names[["street", "borough"]].merge(pairs[pairs.site_id.isin(table.index)], on="site_id").round(3).to_csv(OUT / "q9_hours.csv", index=False)
    curve.to_csv(OUT / "q9_day_index.csv")
    # Repeat the result with other hours and stricter rules.
    tests = {f"{hours[0]:02d}:00 to {hours[-1]}:59": link_by_site(pairs, hours, len(hours))
             for hours in (range(6, 22), range(9, 19))}
    tests["daytime, at least 2 counted days"] = table.daytime[table.days >= 2]
    tests["daytime, counter within 30 m of the line"] = table.daytime[
        table.index.isin(matches.site_id[matches.metres_from_line <= 30])]
    results = {
        "sites_with_usable_weekdays": int(counts.site_id.nunique()),
        "sites_matched": int(matches.site_id.nunique()), "sites_compared": len(table),
        "counted_days": int(table.days.sum()), "sites_with_one_day": int((table.days == 1).sum()),
        "sites_per_borough": table.borough.value_counts().to_dict(),
        "all_hours": summary(table.all_hours), "daytime": summary(table.daytime),
        "busiest_hour_is_slowest_hour": int((table.busiest_hour == table.slowest_hour).sum()),
        "slowest_hour_14_to_17": int(table.slowest_hour.between(14, 17).sum()),
        "speed_in_busiest_3_daytime_hours_against_quietest_3": {
            "median_percent": round(table.percent_speed_in_busiest_3_hours.median(), 1),
            "sites_slower": int((table.percent_speed_in_busiest_3_hours < 0).sum())},
        "fewest_bus_trips_in_a_daytime_hour": int(day.trips.min()),
        "sites_with_24_hours": whole_sites,
        "tests": {name: summary(link) for name, link in tests.items()}}
    (OUT / "q9_results.json").write_text(json.dumps(results, indent=2), "utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
