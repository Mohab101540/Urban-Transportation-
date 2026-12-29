"""Draw charts that check the capacity and traffic cleaning.

Reads data/processed/ and writes charts to outputs/eda/.
Usage: python python/eda_capacity_traffic.py
"""
import matplotlib.pyplot as plt
import pandas as pd

from common import PROCESSED
from eda_bus import INK, OUT, SERIES, SOFT, finish

BOROUGHS = {"Manhattan": "#f47230", "Bronx": "#7b4fd6", "Brooklyn": "#257de0",
            "Queens": "#00a383", "Staten Island": "#c2358a"}
PAIRED_EXAMPLE = "144024-S"


def map_sites():
    """Bus stops draw the shape of the city, so a wrong conversion would be obvious."""
    sites = pd.read_parquet(PROCESSED / "count_sites.parquet")
    stops = pd.read_parquet(PROCESSED / "bus_stops.parquet").dropna(subset=["latitude"])
    figure, axis = plt.subplots(figsize=(8, 8))
    axis.scatter(stops.longitude, stops.latitude, s=3, color="#c9c9c9", label="Bus stop")
    for borough, color in BOROUGHS.items():
        rows = sites[sites.borough == borough]
        axis.scatter(rows.longitude, rows.latitude, s=34, color=color, edgecolor="white",
                     linewidth=0.8, label=f"{borough} ({len(rows)})", zorder=3)
    axis.set_aspect(1 / 0.76)  # one degree of longitude is 0.76 of one of latitude here
    axis.set_xlabel("Longitude")
    axis.set_ylabel("Latitude")
    axis.legend(frameon=False, loc="upper left", labelcolor=INK)
    # finish() places the subtitle for wide charts, and it would overlap on this tall one.
    axis.set_title("Converted counting sites line up with the city and its boroughs", loc="left",
                   fontsize=13, fontweight="bold", color=INK, pad=26)
    axis.text(0, 1.015, f"{len(sites)} traffic counting sites, colored by published borough",
              transform=axis.transAxes, color=SOFT)
    figure.savefig(OUT / "traffic_sites_map.png", bbox_inches="tight", facecolor="white")
    plt.close(figure)


def paired_recorders():
    """Draw the two recorders at one site after they were separated."""
    counts = pd.read_parquet(PROCESSED / "traffic_counts.parquet")
    rows = counts[counts.site_id == PAIRED_EXAMPLE].copy()
    rows["time"] = (pd.to_datetime(rows.date_key.astype(str))
                    + pd.to_timedelta(rows.hour, unit="h")  # hour * 60 overflows int8
                    + pd.to_timedelta(rows.minute, unit="min"))
    figure, axis = plt.subplots(figsize=(10, 3.8))
    for number, color in ((1, SERIES["Local"]), (2, SERIES["SBS"])):
        line = rows[rows.series == number]
        axis.plot(line.time, line.volume, color=color, linewidth=1.2)
        axis.annotate(f"Series {number}", (line.time.iloc[-1], line.volume.iloc[-1]), (6, 0),
                      textcoords="offset points", va="center", color=INK)
    axis.set_ylim(0)
    axis.set_ylabel("Vehicles per 15 minutes", color=SOFT)
    axis.xaxis.set_major_locator(plt.matplotlib.dates.DayLocator(range(18, 32, 2)))
    axis.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%d %b"))
    finish(figure, axis, "Two recorders on 3 Avenue Bridge counted very different volumes",
           "Segment 144024, southbound, October 2023, after separating the two series",
           "traffic_paired_series")


if __name__ == "__main__":
    map_sites()
    paired_recorders()
