"""Group bus routes and stations by the shape of their weekday (Q8, K-means).

Reads data/processed/ and writes q8_* tables and charts to outputs/eda/.
Each place is described by 24 numbers: the share of its weekday riders in each hour.
Size therefore plays no part. Buses and stations are clustered separately.
Usage: python python/cluster_patterns.py
"""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_samples, silhouette_score

from clean_subway import hourly_share
from common import PROCESSED
from eda_busiest import rank_by_riders
from eda_bus import INK, OUT, SERIES, SOFT, finish

HOURS = [f"hour_{hour}" for hour in range(24)]
MIN_RIDERS = 250            # per weekday, about 10 an hour. Below this a few people change the shape
TESTED_MINIMUMS = [100, 250, 500, 1000]
TESTED_K = range(1, 9)
SEED = 42                   # fixed, so every run gives the same clusters
STARTS = 20                 # K-means keeps the best of 20 starting points
# Names in order, from the largest to the smallest share of riders between 05:00 and 09:59.
NAMES = {"bus": ["Peak-only", "All-day"], "station": ["Morning", "Two-peak", "Evening"]}
COLORS = {"Peak-only": SERIES["Express"], "All-day": SERIES["Local"],
          "Morning": SERIES["SBS"], "Two-peak": "#8a8a8a", "Evening": SERIES["Local"]}


def fit(shares, k, seed=SEED):
    """Run K-means on the 24 hourly shares. The fixed seed gives the same groups in every run."""
    return KMeans(n_clusters=k, n_init=STARTS, random_state=seed).fit(shares[HOURS].to_numpy())


def score_k(shares):
    """Elbow and silhouette for each number of clusters."""
    rows = []
    for k in TESTED_K:
        model = fit(shares, k)
        rows.append({"k": k, "inertia": model.inertia_, "silhouette": np.nan if k == 1 else
                     silhouette_score(shares[HOURS].to_numpy(), model.labels_)})
    table = pd.DataFrame(rows).set_index("k")
    table["unexplained_pct"] = 100 * table.inertia / table.inertia.iloc[0]
    # The elbow is the point furthest below a straight line from the first k to the last.
    x = np.linspace(0, 1, len(table))
    y = (table.inertia - table.inertia.iloc[-1]) / (table.inertia.iloc[0] - table.inertia.iloc[-1])
    table["elbow_distance"] = 1 - x - y
    return table


def cluster(shares, names, seed=SEED):
    """Name each place's cluster. Clusters are ordered by their morning share."""
    model = fit(shares, len(names), seed)
    morning = model.cluster_centers_[:, 5:10].sum(axis=1)
    name_of = dict(zip(np.argsort(-morning), names))
    return pd.Series(model.labels_, index=shares.index, name="cluster").map(name_of)


def stability(shares, labels, names, rides, calendar):
    """Do other random starts, or half a year of data, give the same clusters?"""
    others = [adjusted_rand_score(labels, cluster(shares, names, seed)) for seed in range(10)]
    weekday = rides.merge(calendar.loc[calendar.day_type == "Weekday", ["date_key", "month"]],
                          on="date_key")
    halves = []
    for first in (True, False):
        half = hourly_share(weekday[(weekday.month <= 6) == first]).dropna()
        halves.append(cluster(half[half.index.isin(shares.index)], names))
    both = pd.concat(halves, axis=1, keys=["first", "second"]).dropna()
    return {"lowest_agreement_with_10_other_seeds": min(others), "places_in_both_halves": len(both),
            "same_cluster_in_both_halves": float((both["first"] == both["second"]).mean())}


def describe(shares, labels, ranking):
    """What each cluster looks like. Weekend riders and borough were not used to form it."""
    rows = {}
    ranking = ranking.reindex(shares.index)
    ratio = ranking.weekend_riders_per_day / ranking.weekday_riders_per_day
    quality = pd.Series(silhouette_samples(shares[HOURS].to_numpy(), labels), index=shares.index)
    for name in labels.unique():
        chosen = labels == name
        mean = shares.loc[chosen, HOURS].mean()
        rows[name] = {
            "places": int(chosen.sum()),
            "share_of_weekday_riders": float(shares.weekday_riders_per_day[chosen].sum()
                                             / shares.weekday_riders_per_day.sum()),
            "median_weekday_riders": float(shares.weekday_riders_per_day[chosen].median()),
            "busiest_hour": int(mean.to_numpy().argmax()), "busiest_hour_share": float(mean.max()),
            "share_05_09": float(mean.iloc[5:10].sum()), "share_10_14": float(mean.iloc[10:15].sum()),
            "share_15_19": float(mean.iloc[15:20].sum()),
            "median_weekend_pct_of_weekday": float(100 * ratio[chosen].median()),
            "mean_silhouette": float(quality[chosen].mean()),
            "closer_to_another_cluster": int((quality[chosen] < 0).sum())}
    return rows


def study(kind, shares, rides, calendar, groups):
    """Cluster one kind of place, then test whether other minimum sizes give the same groups."""
    names = NAMES[kind]
    kept = shares[shares.weekday_riders_per_day >= MIN_RIDERS]
    scores, labels = score_k(kept), cluster(kept, names)
    # Repeat the clustering with other minimum numbers of riders.
    minimums = {}
    for minimum in TESTED_MINIMUMS:
        other = shares[shares.weekday_riders_per_day >= minimum]
        found = cluster(other, names)
        common = found.index.intersection(labels.index)
        table = score_k(other)
        best = int(table.silhouette.idxmax())
        minimums[minimum] = {
            "places": len(other), "left_out": len(shares) - len(other),
            "riders_left_out_pct": float(100 * (1 - other.weekday_riders_per_day.sum()
                                                / shares.weekday_riders_per_day.sum())),
            "best_k_by_elbow": int(table.elbow_distance.idxmax()),
            "best_k_by_silhouette": best, "best_silhouette": float(table.silhouette[best]),
            "cluster_sizes_at_best_k": sorted(np.bincount(fit(other, best).labels_).tolist()),
            "silhouette_at_chosen_k": float(table.silhouette[len(names)]),
            "places_left_from_each_cluster": labels[common].value_counts().to_dict(),
            "places_that_change_cluster": int((found[common] != labels[common]).sum())}
    ranking = rank_by_riders(rides, "complex_id", calendar)
    return kept, labels, scores, {
        "minimum_weekday_riders": MIN_RIDERS, "clusters": describe(kept, labels, ranking),
        "variation_explained_pct": float(100 - scores.unexplained_pct[len(names)]),
        "by_group": pd.crosstab(groups.reindex(kept.index), labels).to_dict("index"),
        "stability": stability(kept, labels, names, rides, calendar), "other_minimums": minimums}


def service_when_quiet(labels, calendar):
    """Share of route-hours in which the speed data shows no bus, so nobody could travel."""
    rides = pd.read_parquet(PROCESSED / "bus_ridership.parquet",
                            columns=["route_id", "date_key", "hour", "service_status"])
    rides = rides.merge(calendar[["date_key", "day_type"]], on="date_key")
    rides["cluster"] = rides.route_id.map(labels)
    no_bus = rides.service_status == "no_service_seen"
    midday = (rides.day_type == "Weekday") & rides.hour.between(10, 14)
    weekend = (rides.day_type == "Weekend") & rides.hour.between(5, 22)
    return {when: no_bus[chosen].groupby(rides.cluster[chosen]).mean().to_dict()
            for when, chosen in (("weekday_10_14", midday), ("weekend_05_22", weekend))}


def chart_k(scores):
    """Draw the elbow and silhouette charts used to choose the number of clusters."""
    figure, (elbow, silhouette) = plt.subplots(1, 2, figsize=(11, 3.9))
    figure.subplots_adjust(wspace=0.22)
    for axis, column in ((elbow, "unexplained_pct"), (silhouette, "silhouette")):
        for kind, color, label in (("bus", SERIES["Local"], "Bus routes"),
                                   ("station", SERIES["SBS"], "Stations")):
            values, chosen = scores[kind][column], len(NAMES[kind])
            axis.plot(values.index, values, color=color, linewidth=2, marker="o", markersize=5,
                      markeredgecolor="white", label=label)
            axis.scatter(chosen, values[chosen], s=130, facecolor="none", edgecolor=INK,
                         linewidth=1.5, zorder=3)
        axis.set_ylim(0)
        axis.set_xticks(list(TESTED_K))
        axis.set_xlabel("Number of clusters")
        axis.grid(axis="x", visible=False)
    elbow.legend(frameon=False, labelcolor=INK)
    elbow.set_ylabel("Variation left inside clusters, %")
    silhouette.set_ylabel("Silhouette score (higher is better)")
    silhouette.set_title("Silhouette", loc="left", fontsize=10, color=SOFT)
    finish(figure, elbow, "Buses form two clear groups. Stations are less clear-cut",
           "Elbow. The circles mark the number we chose", "q8_choose_k")


def chart_patterns(kind, shares, labels, places, spots, title):
    """Average share of riders by hour. `spots` holds the hour where each name is written."""
    figure, axis = plt.subplots(figsize=(9, 4))
    for name in NAMES[kind]:
        mean = 100 * shares.loc[labels == name, HOURS].mean().to_numpy()
        axis.plot(range(24), mean, color=COLORS[name], linewidth=2.2)
        hour, dx, dy = spots[name]
        axis.annotate(f"{name} ({(labels == name).sum()} {places})", (hour, mean[hour]),
                      xytext=(dx, dy), textcoords="offset points", color=INK)
    axis.set_ylim(0)
    axis.set_xlim(0, 23)
    axis.set_xticks(range(0, 24, 3), [f"{hour:02d}:00" for hour in range(0, 24, 3)])
    axis.grid(axis="x", visible=False)
    axis.set_ylabel("Percent of weekday riders")
    finish(figure, axis, title, "Average share of weekday riders by hour in each cluster, 2023",
           f"q8_{kind}_patterns")


def chart_map(stations):
    """Draw the map of stations, coloured by cluster."""
    figure, axis = plt.subplots(figsize=(8.6, 8.2))
    stations = stations.sort_values("weekday_riders_per_day", ascending=False)
    axis.scatter(stations.longitude, stations.latitude, s=stations.weekday_riders_per_day / 260,
                 color=stations.cluster.map(COLORS), alpha=0.75, edgecolor="white", linewidth=0.6)
    for name in NAMES["station"]:
        axis.scatter([], [], s=70, color=COLORS[name], alpha=0.75,
                     label=f"{name} ({(stations.cluster == name).sum()})")
    axis.legend(title="Busiest part of the day", loc="upper left", frameon=False, labelcolor=INK)
    axis.set_aspect(1 / np.cos(np.radians(40.73)))
    axis.grid(False)
    axis.set_xticks([])
    axis.set_yticks([])
    axis.spines[:].set_visible(False)
    for borough, x, y in (("Bronx", -73.800, 40.868), ("Queens", -73.775, 40.735),
                          ("Brooklyn", -73.880, 40.618), ("Manhattan", -74.030, 40.775)):
        axis.text(x, y, borough, color=SOFT, fontsize=12, ha="center")
    axis.set_title("Evening stations fill central Manhattan, morning stations surround it",
                   loc="left", fontsize=13, fontweight="bold", color=INK, pad=26)
    axis.annotate("NYC stations by cluster. Circle area shows weekday riders, 2023", (0, 1),
                  xycoords="axes fraction", xytext=(0, 9), textcoords="offset points", color=SOFT)
    figure.savefig(OUT / "q8_station_map.png", bbox_inches="tight", facecolor="white")
    plt.close(figure)


def main():
    """Cluster bus routes and stations, then save the results and charts."""
    calendar = pd.read_parquet(PROCESSED / "calendar.parquet")
    routes = pd.read_parquet(PROCESSED / "bus_routes.parquet").set_index("route_id")
    places = pd.read_parquet(PROCESSED / "station_complexes.parquet").set_index("complex_id")
    columns = ["date_key", "hour", "ridership"]
    data = {}
    for kind, share, table, key, groups in (
            ("bus", "bus_hourly_share", "bus_ridership", "route_id", routes.primary_route_type),
            ("station", "station_hourly_share", "subway_ridership", "complex_id", places.borough)):
        shares = pd.read_parquet(PROCESSED / f"{share}.parquet").set_index(key)
        rides = pd.read_parquet(PROCESSED / f"{table}.parquet", columns=[key] + columns)
        data[kind] = study(kind, shares, rides.rename(columns={key: "complex_id"}), calendar, groups)

    scores = {kind: values[2] for kind, values in data.items()}
    pd.concat(scores, names=["kind"]).round(4).to_csv(OUT / "q8_k_scores.csv")
    results = {kind: values[3] for kind, values in data.items()}
    results["bus"]["share_of_route_hours_without_a_bus"] = service_when_quiet(data["bus"][1], calendar)
    (OUT / "q8_results.json").write_text(json.dumps(results, indent=2), "utf-8")
    for kind, details in (("bus", routes[["borough", "primary_route_type"]]),
                          ("station", places[["name", "borough", "latitude", "longitude"]])):
        shares, labels = data[kind][:2]
        table = pd.concat([labels, shares.weekday_riders_per_day.round(1)], axis=1).join(details)
        table.rename_axis("route_id" if kind == "bus" else "complex_id").to_csv(
            OUT / f"q8_{kind}_clusters.csv")
        if kind == "station":
            chart_map(table)

    chart_k(scores)
    chart_patterns("bus", *data["bus"][:2], "routes", {"Peak-only": (7, 12, -4), "All-day": (19, 14, 6)},
                   "A few bus routes are used only at peak times, most are used all day")
    chart_patterns("station", *data["station"][:2], "stations",
                   {"Morning": (7, -118, -4), "Two-peak": (9, 14, 12), "Evening": (17, 12, 2)},
                   "Stations are busiest in the morning, in the evening, or both")
    print(json.dumps(results, indent=2))
    print(pd.concat(scores).round(3).to_string())


if __name__ == "__main__":
    main()
