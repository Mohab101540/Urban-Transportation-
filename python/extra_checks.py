"""Follow-up checks on questions raised by explore_data.py.

1. Repeated speed rows: double counts, or one hour split into parts?
2. Missing subway hours: quiet nights, or closures?
3. Clock-change hours, route BX18, paired traffic counts and file checksums.

Results are written to outputs/exploration/extra_checks.json.
Usage: python python/extra_checks.py
"""
import calendar
import gzip
import hashlib
import json

import numpy as np
import pandas as pd

from explore_data import OUT, RAW, SPEED_KEY, files

SAME_VALUES = ["average_travel_time", "bus_trip_count"]


def compare_repeats(frame, ignored):
    """Describe rows that share every key column except `ignored`."""
    key = [c for c in SPEED_KEY if c != ignored]
    rows = frame[frame.duplicated(key, keep=False)]
    if rows.empty:
        return {"groups": 0, "rows": 0, "groups_with_identical_values": 0, "trips": 0}
    groups = rows.groupby(key)
    identical = (groups[SAME_VALUES].nunique() == 1).all(axis=1)
    return {"groups": len(identical), "rows": len(rows),
            "groups_with_identical_values": int(identical.sum()),
            "trips": int(rows.bus_trip_count.sum())}


def check_speeds():
    """Test for each month whether repeated speed rows are copies or different trips."""
    result = {}
    for path in files("bus_speeds"):
        frame = pd.read_csv(path, usecols=SPEED_KEY + SAME_VALUES)
        month = int(frame.month.iloc[0])
        order = compare_repeats(frame, "stop_order")
        order["routes"] = int(frame[frame.duplicated(
            [c for c in SPEED_KEY if c != "stop_order"], keep=False)].route_id.nunique())
        result[f"2023-{month:02d}"] = {
            "rows": len(frame),
            "trips_per_day": round(frame.bus_trip_count.sum()
                                   / calendar.monthrange(2023, month)[1]),
            "differ_only_in_stop_order": order,
            "differ_only_in_road_distance": compare_repeats(frame, "road_distance"),
        }
    return result


def check_subway_gaps():
    """Measure how many station-hours are missing and how long each gap is."""
    parts = [pd.read_csv(p, usecols=["transit_timestamp", "station_complex_id"],
                         dtype={"station_complex_id": str}) for p in files("subway_ridership")]
    seen = pd.concat(parts)
    seen["transit_timestamp"] = pd.to_datetime(seen.transit_timestamp)
    hours = pd.date_range("2023-01-01", "2023-12-31 23:00", freq="h")
    hours = hours[hours != pd.Timestamp("2023-03-12 02:00")]  # this hour did not exist
    grid = (seen.assign(present=True)
            .pivot(index="transit_timestamp", columns="station_complex_id", values="present")
            .reindex(hours).notna())
    missing = ~grid
    gaps = []
    for station in missing:
        flags = missing[station].to_numpy()
        edges = np.flatnonzero(np.diff(np.r_[0, flags.astype(int), 0]))
        for start, stop in zip(edges[::2], edges[1::2]):
            gaps.append((station, str(hours[start]), int(stop - start)))
    gaps = pd.DataFrame(gaps, columns=["station_complex_id", "start", "hours"])
    gaps.sort_values("hours", ascending=False).query("hours >= 24").to_csv(
        OUT / "subway_long_gaps.csv", index=False)
    by_hour = missing.groupby(missing.index.hour).sum().sum(axis=1)
    return {
        "missing_station_hours": int(missing.to_numpy().sum()),
        "share_between_midnight_and_5am": float(by_hour.loc[0:4].sum() / by_hour.sum()),
        "missing_by_hour": {int(h): int(n) for h, n in by_hour.items()},
        "gaps": len(gaps),
        "hours_in_gaps_up_to_6h": int(gaps.hours[gaps.hours <= 6].sum()),
        "hours_in_gaps_7_to_23h": int(gaps.hours[gaps.hours.between(7, 23)].sum()),
        "hours_in_gaps_24h_or_more": int(gaps.hours[gaps.hours >= 24].sum()),
        "stations_with_gap_24h_or_more": int(
            gaps.station_complex_id[gaps.hours >= 24].nunique()),
        "longest_gaps": gaps.nlargest(5, "hours").to_dict("records"),
    }


def riders_at(folder, week, hours):
    """Riders of the whole city in the given hours of one weekly file."""
    frame = pd.read_csv(RAW / folder / f"{week}.csv.gz")
    return {h: int(frame.ridership[frame.transit_timestamp.str.startswith(h)].sum())
            for h in hours}


def check_bx18():
    """Riders per month on BX18, the one route missing from the speed data."""
    monthly = {}
    for path in files("bus_ridership"):
        frame = pd.read_csv(path, usecols=["transit_timestamp", "bus_route", "ridership"])
        frame = frame[(frame.bus_route == "BX18") & (frame.ridership > 0)]
        for month, riders in frame.groupby(frame.transit_timestamp.str[:7]).ridership.sum().items():
            monthly[month] = monthly.get(month, 0) + int(riders)
    return monthly


def check_paired_counts():
    """Compare the two volumes published for the same site and time."""
    frame = pd.read_csv(RAW / "traffic_counts.csv.gz")
    key = ["segmentid", "direction", "yr", "m", "d", "hh", "mm"]
    frame["series"] = frame.groupby(key).cumcount()
    pairs = frame.pivot_table(index=key, columns="series", values="vol").dropna()
    return {f"{segment} {direction}": {
        "pairs": len(g), "correlation": round(float(g[0].corr(g[1])), 2),
        "mean_volumes": [round(float(g[0].mean()), 1), round(float(g[1].mean()), 1)]}
        for (segment, direction), g in pairs.groupby(level=[0, 1])}


def check_checksums():
    """Calculate every checksum again and compare it with the record of the download."""
    manifest = json.loads((RAW / "manifest.json").read_text("utf-8"))
    correct = 0
    for name, record in manifest.items():
        digest = hashlib.sha256()
        with gzip.open(RAW / name, "rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
        correct += digest.hexdigest() == record["sha256_uncompressed"]
    return {"files": len(manifest), "matching": correct}


def main():
    """Run all extra checks and save the results."""
    march = ["2023-03-12T01", "2023-03-12T02", "2023-03-12T03"]
    november = ["2023-11-05T00", "2023-11-05T01", "2023-11-05T02"]
    results = {
        "speed_repeats": check_speeds(),
        "subway_gaps": check_subway_gaps(),
        "clock_change_riders": {
            name: riders_at(folder, "2023-03-12", march)
            | riders_at(folder, "2023-10-29", ["2023-10-29T01"])
            | riders_at(folder, "2023-11-05", november)
            for name, folder in (("bus", "bus_ridership"), ("subway", "subway_ridership"))},
        "bx18_riders_by_month": check_bx18(),
        "paired_traffic_counts": check_paired_counts(),
        "checksums": check_checksums(),
    }
    (OUT / "extra_checks.json").write_text(json.dumps(results, indent=2), "utf-8")
    print(json.dumps(results))


if __name__ == "__main__":
    main()
