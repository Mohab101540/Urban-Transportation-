"""Rank the busiest bus routes and subway stations (Q3) and map the stations.

Reads data/processed/ and writes q3_* tables and charts to outputs/eda/.
Usage: python python/eda_busiest.py
"""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import PROCESSED
from eda_bus import INK, OUT, SERIES, SOFT, finish

BUS, SUBWAY = SERIES["Local"], SERIES["SBS"]  # the same colours as the bus and subway comparison
TOP = 10
CENTRE = {"longitude": (-74.030, -73.948), "latitude": (40.700, 40.7725)}  # Manhattan below 62 St
PENN = "34 St-Penn Station"
# Where the map labels go (longitude, latitude), so that they do not cover each other.
LABELS = {"611": (-74.0085, 40.7635), "164": (-74.0130, 40.7590), "318": (-74.0130, 40.7475),
          "614": (-74.0040, 40.7700), "610": (-73.9665, 40.7475), "607": (-73.9685, 40.7425),
          "602": (-73.9670, 40.7365), "628": (-73.9885, 40.7060),
          "616": (-73.836, 40.8000), "447": (-73.800, 40.7800)}


def rank_by_riders(rides, key, calendar):
    """One row per route or station, busiest first, with its share of all riders."""
    days = calendar.day_type.value_counts()
    totals = rides.merge(calendar[["date_key", "day_type"]], on="date_key").pivot_table(
        index=key, columns="day_type", values="ridership", aggfunc="sum", fill_value=0)
    table = pd.DataFrame({"riders_2023": rides.groupby(key).ridership.sum()})
    table["share"] = table.riders_2023 / table.riders_2023.sum()
    table["weekday_riders_per_day"] = totals.Weekday / days.Weekday
    table["weekend_riders_per_day"] = totals.Weekend / days.Weekend
    table = table.sort_values("riders_2023", ascending=False)
    table.insert(0, "rank", table.riders_2023.rank(ascending=False, method="min").astype(int))
    table["cumulative_share"] = table.share.cumsum()
    return table


def concentration(table):
    """How much of the demand a few places carry."""
    top = {kind: set(table[f"{kind}_riders_per_day"].nlargest(TOP).index)
           for kind in ("weekday", "weekend")}
    needed = int((table.cumulative_share < 0.5).sum()) + 1
    by_borough = table.groupby("borough").agg(places=("share", "size"), riders=("riders_2023", "sum"),
                                              share=("share", "sum"))
    return {"places": len(table), f"top_{TOP}_share": float(table.share.head(TOP).sum()),
            "places_carrying_half_of_riders": needed,
            "as_share_of_places": needed / len(table),
            "their_boroughs": table.head(needed).borough.value_counts().to_dict(),
            "share_of_the_quieter_half": float(table.share.iloc[len(table) // 2:].sum()),
            f"weekday_top_{TOP}_missing_from_weekend_top_{TOP}": sorted(top["weekday"] - top["weekend"]),
            "busiest_on_weekdays": table.weekday_riders_per_day.idxmax(),
            "busiest_at_weekends": table.weekend_riders_per_day.idxmax(),
            "by_borough": by_borough.to_dict("index")}


def bars(table, labels, color, title, subtitle, name):
    """Draw the ten busiest places as sorted bars."""
    top = table.head(TOP).iloc[::-1]
    millions = top.riders_2023 / 1e6
    figure, axis = plt.subplots(figsize=(9, 4.4))
    axis.barh(labels[top.index], millions, height=0.62, color=color)
    for position, value in enumerate(millions):
        axis.text(value + millions.max() * 0.01, position, f"{value:.1f}", va="center", color=INK)
    axis.grid(axis="y", visible=False)
    axis.tick_params(axis="y", length=0, labelcolor=INK)
    axis.spines["left"].set_visible(False)
    axis.set_xlabel("Million riders in 2023")
    finish(figure, axis, title, subtitle, name)


def station_map(stations, labels):
    """Whole city on the left, central Manhattan enlarged on the right."""
    open_ = stations[stations.has_ridership].sort_values("riders_2023", ascending=False)
    closed = stations[~stations.has_ridership]
    figure, (city, centre) = plt.subplots(1, 2, figsize=(12, 7.4), width_ratios=[1.45, 1])
    look = {"color": SUBWAY, "alpha": 0.6, "edgecolor": "white", "linewidth": 0.7}
    for axis in (city, centre):  # one scale, so one legend explains both maps
        axis.scatter(open_.longitude, open_.latitude, s=open_.riders_2023 / 1e6 * 18, **look)
        axis.set_aspect(1 / np.cos(np.radians(40.73)))
        axis.grid(False)
        axis.set_xticks([])
        axis.set_yticks([])
        axis.spines[:].set_visible(False)
    for millions in (1, 10, 40):
        city.scatter([], [], s=millions * 18, label=f"{millions}", **look)
    city.legend(title="Million riders", loc="upper left", frameon=False, labelcolor=INK,
                labelspacing=1.4, borderpad=1.2, handletextpad=1.3)
    city.scatter(closed.longitude, closed.latitude, s=14, facecolor="white", edgecolor=SOFT,
                 linewidth=0.8)
    city.annotate("Staten Island: 19 of 21\nstations have no data", (-74.15, 40.545), xytext=(8, -30),
                  textcoords="offset points", color=SOFT, fontsize=9)
    for borough, x, y in (("Bronx", -73.800, 40.868), ("Queens", -73.775, 40.735),
                          ("Brooklyn", -73.880, 40.618), ("Manhattan", -74.045, 40.79)):
        city.text(x, y, borough, color=SOFT, fontsize=12, ha="center")

    (west, east), (south, north) = CENTRE["longitude"], CENTRE["latitude"]
    centre.set_xlim(west, east)
    centre.set_ylim(south, north)
    city.add_patch(plt.Rectangle((west, south), east - west, north - south, fill=False,
                                 edgecolor=SOFT, linewidth=0.9))
    centre.spines[:].set_visible(True)
    for row in open_.head(TOP).itertuples():
        inside = west < row.longitude < east and south < row.latitude < north
        (centre if inside else city).annotate(
            f"{int(row.rank)}. {labels[row.Index]}", (row.longitude, row.latitude),
            xytext=LABELS[row.Index], textcoords="data", ha="center", va="center", color=INK,
            fontsize=9, arrowprops={"arrowstyle": "-", "color": SOFT, "linewidth": 0.8},
            bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 1})
    centre.set_title("Central Manhattan, enlarged (box on the left)", loc="left", fontsize=10,
                     color=SOFT)
    city.set_title("Half of all riders enter at 63 of 428 stations, most of them in Manhattan",
                   loc="left", fontsize=13, fontweight="bold", color=INK, pad=26)
    city.annotate("NYC subway and tram stations by riders in 2023. Circle area shows riders", (0, 1),
                  xycoords="axes fraction", xytext=(0, 9), textcoords="offset points", color=SOFT)
    figure.savefig(OUT / "q3_station_map.png", bbox_inches="tight", facecolor="white")
    plt.close(figure)


def main():
    """Rank routes and stations, then save the tables, charts and map."""
    calendar = pd.read_parquet(PROCESSED / "calendar.parquet")
    columns = ["date_key", "ridership"]
    routes = rank_by_riders(pd.read_parquet(PROCESSED / "bus_ridership.parquet",
                                            columns=["route_id"] + columns), "route_id", calendar)
    details = pd.read_parquet(PROCESSED / "bus_routes.parquet").set_index("route_id")
    routes = routes.join(details[["borough", "primary_route_type"]])
    if (routes.riders_2023 != details.riders_2023.reindex(routes.index)).any():
        raise SystemExit("Route totals differ from bus_routes")

    places = pd.read_parquet(PROCESSED / "station_complexes.parquet").set_index("complex_id")
    stations = rank_by_riders(pd.read_parquet(PROCESSED / "subway_ridership.parquet",
                                              columns=["complex_id"] + columns), "complex_id", calendar)
    stations = stations.join(places)
    # Short names are easier to read, but some stations share one.
    short = stations.name.str.replace(r" \(.*", "", regex=True)
    labels = short.where(~short.isin(short.head(TOP)[short.head(TOP).duplicated()]), stations.name)
    labels = labels.str.replace("/Port Authority Bus Terminal", "")
    labels = labels.str.replace("Jackson Hts-Roosevelt Av/74 St-Broadway", "Jackson Hts-Roosevelt Av")

    # SBS and ordinary buses with the same number have separate codes, such as M15+ and M15.
    combined = routes.groupby(routes.index.str.rstrip("+")).riders_2023.sum().nlargest(5)
    results = {"routes": concentration(routes), "stations": concentration(stations),
               "routes_with_sbs_and_ordinary_combined": combined.to_dict(),
               "two_penn_stations_combined": int(stations.riders_2023[short == PENN].sum()),
               "tram_ranks": stations["rank"][stations["mode"] == "tram"].to_dict()}
    routes.round(4).to_csv(OUT / "q3_routes.csv")
    stations.drop(columns=["latitude", "longitude", "has_ridership"]).round(4).to_csv(
        OUT / "q3_stations.csv")
    (OUT / "q3_results.json").write_text(json.dumps(results, indent=2), "utf-8")

    bars(routes, routes.index.to_series() + "  " + routes.primary_route_type + ", " + routes.borough,
         BUS, "Queens has five of the ten busiest bus routes",
         "NYC bus routes by riders, 2023, with main route type and borough", "q3_busiest_routes")
    bars(stations, labels, SUBWAY, "Eight of the ten busiest stations are in Manhattan",
         "NYC subway stations by riders entering, 2023", "q3_busiest_stations")
    station_map(places.join(stations[["rank", "riders_2023"]]), labels)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
