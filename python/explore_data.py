"""Profile the raw files and test the assumptions in the Phase 1 plan.

Reads data/raw/ one file at a time (about 2 GB of memory was free on the
development machine) and changes nothing there. Results are written to outputs/exploration/:
    results.json        every number quoted in documentation/phase2_exploration.md
    column_profile.csv  type, missing values and range for every column
    route_coverage.csv  each bus route: riders, zero hours, speed and capacity rows

Usage: python python/explore_data.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from common import fix_route

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs" / "exploration"

SPEED_KEY = ["year", "month", "day_of_week", "hour_of_day", "route_id", "direction",
             "route_type", "stop_order", "timepoint_stop_id", "next_timepoint_stop_id",
             "road_distance"]  # the same stops can appear with two path lengths


def files(folder):
    """List the raw files of one dataset, or stop if there are none."""
    found = sorted((RAW / folder).glob("*.csv.gz"))
    if not found:
        raise SystemExit(f"No files in {RAW / folder}. Run download_data.py first.")
    return found


class ColumnProfile:
    """Accumulate per-column statistics over several files."""

    def __init__(self, source):
        """Start an empty profile for one dataset."""
        self.source, self.rows, self.columns = source, 0, {}

    def add(self, frame):
        """Update type, missing values, minimum and maximum with one more file."""
        self.rows += len(frame)
        for name, col in frame.items():
            entry = self.columns.setdefault(
                name, {"type": str(col.dtype), "missing": 0, "min": None, "max": None})
            entry["missing"] += int(col.isna().sum())
            values = col.dropna()
            if len(values):
                low, high = values.min(), values.max()
                entry["min"] = low if entry["min"] is None else min(entry["min"], low)
                entry["max"] = high if entry["max"] is None else max(entry["max"], high)

    def table(self):
        """Return the profile as one row per column."""
        return [{"source": self.source, "column": name, "rows": self.rows, **stats}
                for name, stats in self.columns.items()]


def profile_ridership(folder, id_column, source):
    """Return column profile, summary numbers and per-id totals."""
    profile, duplicates, zero_rows, total = ColumnProfile(source), 0, 0, 0.0
    per_id, hours, negative, fractional = [], [], 0, 0
    for path in files(folder):
        frame = pd.read_csv(path, dtype={id_column: str})
        profile.add(frame)
        key = ["transit_timestamp", id_column]
        duplicates += int(frame.duplicated(key).sum())
        zero_rows += int((frame.ridership == 0).sum())
        negative += int((frame.ridership < 0).sum())
        fractional += int((frame.ridership % 1 != 0).sum())
        total += float(frame.ridership.sum())
        per_id.append(frame.groupby(id_column).agg(
            rows=("ridership", "size"), riders=("ridership", "sum"),
            zero_hours=("ridership", lambda s: int((s == 0).sum()))))
        hours.append(frame.groupby("transit_timestamp")[id_column].nunique())
    per_id = pd.concat(per_id).groupby(level=0).sum()
    hours = pd.concat(hours)
    hours.index = pd.to_datetime(hours.index)
    expected = pd.date_range("2023-01-01", "2023-12-31 23:00", freq="h")
    summary = {
        "rows": profile.rows, "riders": total, "duplicate_keys": duplicates,
        "zero_rows": zero_rows, "negative_rows": negative,
        "fractional_rows": fractional, "ids": len(per_id),
        "ids_with_no_riders": int((per_id.riders == 0).sum()),
        "missing_hours": [str(h) for h in expected.difference(hours.index)],
        "ids_reporting_per_hour": {"min": int(hours.min()), "max": int(hours.max())},
        "clock_change_ids": {h: int(hours.get(pd.Timestamp(h), 0)) for h in
                             ("2023-03-12 01:00", "2023-03-12 02:00", "2023-03-12 03:00",
                              "2023-11-05 00:00", "2023-11-05 01:00", "2023-11-05 02:00")},
    }
    return profile, summary, per_id


def check_detail_week(prefix, folder, id_column):
    """Compare the full-detail week with the portal-aggregated file."""
    parts, rows, duplicate_rows, fare_classes = [], 0, 0, set()
    for path in sorted((RAW / "detail_week").glob(f"{prefix}_*.csv.gz")):
        frame = pd.read_csv(path, usecols=["transit_timestamp", id_column, "payment_method",
                                           "fare_class_category", "ridership", "transfers"],
                            dtype={id_column: str})
        rows += len(frame)
        duplicate_rows += int(frame.duplicated(
            ["transit_timestamp", id_column, "payment_method", "fare_class_category"]).sum())
        fare_classes.update(frame.fare_class_category.unique())
        parts.append(frame.groupby(["transit_timestamp", id_column])[
            ["ridership", "transfers"]].sum())
    detail = pd.concat(parts).sort_index()
    summed = pd.concat(pd.read_csv(p, dtype={id_column: str}) for p in files(folder)
                       if "2023-05-07" <= p.name[:10] <= "2023-05-14")
    summed = summed[summed.transit_timestamp.between("2023-05-08", "2023-05-15",
                                                     inclusive="left")]
    summed = summed.groupby(["transit_timestamp", id_column])[
        ["ridership", "transfers"]].sum().sort_index()
    same_keys = detail.index.equals(summed.index)
    return {"detail_rows": rows, "duplicate_detail_keys": duplicate_rows,
            "fare_classes": len(fare_classes), "aggregated_rows": len(summed),
            "same_keys": same_keys,
            "largest_difference": float((detail - summed).abs().max().max())
            if same_keys else None}


def profile_speeds():
    """Examine the raw speed data: repeated rows, gaps, unusual values and wrong weekdays."""
    profile, totals = ColumnProfile("S2"), []
    count = dict.fromkeys(["duplicate_keys", "duplicate_keys_ignoring_distance", "under_5_trips", "zero_distance",
                           "speed_mismatch", "weekday_mismatch", "over_30_mph",
                           "under_2_mph", "coord_gaps_fillable", "coord_gaps",
                           "coord_gap_rows"], 0)
    route_types, route_boroughs, stops = [], [], []
    for path in files("bus_speeds"):
        frame = pd.read_csv(path)
        profile.add(frame)
        count["duplicate_keys"] += int(frame.duplicated(SPEED_KEY).sum())
        count["duplicate_keys_ignoring_distance"] += int(
            frame.duplicated(SPEED_KEY[:-1]).sum())
        count["coord_gap_rows"] += int(frame[["timepoint_stop_latitude",
                                              "next_timepoint_stop_latitude"]]
                                       .isna().any(axis=1).sum())
        count["under_5_trips"] += int((frame.bus_trip_count < 5).sum())
        count["zero_distance"] += int((frame.road_distance <= 0).sum())
        count["over_30_mph"] += int((frame.average_road_speed > 30).sum())
        count["under_2_mph"] += int((frame.average_road_speed < 2).sum())
        # Published speed should equal distance / time (miles, minutes).
        derived = frame.road_distance / (frame.average_travel_time / 60)
        count["speed_mismatch"] += int(
            (~np.isclose(derived, frame.average_road_speed, rtol=0.01)).sum())
        count["weekday_mismatch"] += int(
            (pd.to_datetime(frame.timestamp).dt.day_name() != frame.day_of_week).sum())
        route_types.append(frame.groupby(["route_id", "route_type"]).agg(
            rows=("bus_trip_count", "size"), trips=("bus_trip_count", "sum")))
        route_boroughs.append(frame[["route_id", "borough"]].drop_duplicates())
        for end in ("timepoint", "next_timepoint"):
            stops.append(frame[[f"{end}_stop_id", f"{end}_stop_latitude",
                                f"{end}_stop_longitude"]].drop_duplicates()
                         .set_axis(["stop_id", "lat", "lon"], axis=1))
        totals.append(len(frame))
    types = pd.concat(route_types).groupby(level=[0, 1]).sum().reset_index()
    boroughs = pd.concat(route_boroughs).drop_duplicates()
    stops = pd.concat(stops).drop_duplicates()
    known = set(stops.dropna().stop_id)
    gaps = set(stops[stops.lat.isna() | stops.lon.isna()].stop_id)
    count["coord_gaps"] = len(gaps)
    count["coord_gaps_fillable"] = len(gaps & known)
    positions = stops.dropna().groupby("stop_id")
    count["coord_gap_stop_ids"] = sorted(int(s) for s in gaps)
    count["stops"] = int(stops.stop_id.nunique())
    count["stops_with_several_positions"] = int((positions.size() > 1).sum())
    per_type = types.groupby("route_id").route_type.nunique()
    per_borough = boroughs.groupby("route_id").borough.nunique()
    count |= {"rows": profile.rows, "routes": int(types.route_id.nunique()),
              "routes_with_several_types": int((per_type > 1).sum()),
              "routes_with_several_boroughs": int((per_borough > 1).sum()),
              "rows_per_month": totals,
              "route_types": types.groupby("route_type").rows.sum().to_dict()}
    return profile, count, types.groupby("route_id")[["rows", "trips"]].sum()


def profile_capacity():
    """Examine the raw express capacity data: repeated rows, few trips and full loads."""
    frame = pd.read_csv(RAW / "express_capacity.csv.gz")
    profile = ColumnProfile("S3")
    profile.add(frame)
    weights = frame.trips_with_apc
    summary = {
        "rows": len(frame), "routes": int(frame.route.nunique()),
        "weeks": int(frame.week.nunique()),
        "duplicate_keys": int(frame.duplicated(
            ["week", "day_type", "route", "direction", "hour"]).sum()),
        "under_3_trips": int((weights < 3).sum()),
        "at_100_percent": int((frame.load_percentage >= 1).sum()),
        "at_100_percent_max_trips": int(weights[frame.load_percentage >= 1].max()),
        "mean_load_unweighted": float(frame.load_percentage.mean()),
        "mean_load_weighted": float(np.average(frame.load_percentage, weights=weights)),
        "p99_load": float(frame.load_percentage.quantile(0.99)),
    }
    return profile, summary, frame.groupby("route").size()


def profile_traffic():
    """Examine the raw traffic counts: repeated times, zeros and incomplete days."""
    frame = pd.read_csv(RAW / "traffic_counts.csv.gz")
    profile = ColumnProfile("S6")
    profile.add(frame)
    key = ["segmentid", "direction", "yr", "m", "d", "hh", "mm"]
    frame["date"] = pd.to_datetime(dict(year=frame.yr, month=frame.m, day=frame.d))
    repeated = frame[frame.duplicated(key, keep=False)]
    per_day = frame.drop_duplicates(key).groupby(["segmentid", "direction", "date"]).size()
    geometry = frame.groupby("segmentid").wktgeom.nunique()
    summary = {
        "rows": len(frame), "segments": int(frame.segmentid.nunique()),
        "identical_rows": int(frame.duplicated().sum()),
        "repeated_keys": int(repeated.groupby(key).ngroups),
        "largest_repeat": int(frame.groupby(key).size().max()),
        "repeated_keys_with_same_volume": int(
            (repeated.groupby(key).vol.nunique() == 1).sum()),
        "repeated_segments": sorted(int(s) for s in repeated.segmentid.unique()),
        "zero_volume_rows": int((frame.vol == 0).sum()),
        "site_days": len(per_day), "complete_site_days": int((per_day == 96).sum()),
        "median_days_per_segment": float(frame.groupby("segmentid").date.nunique().median()),
        "segments_with_two_locations": [int(s) for s in geometry[geometry > 1].index],
    }
    return profile, summary


def main():
    """Profile all six datasets, test the joins between them and save the results."""
    OUT.mkdir(parents=True, exist_ok=True)
    results, columns = {}, []

    bus_profile, results["S1_bus_ridership"], bus = profile_ridership(
        "bus_ridership", "bus_route", "S1")
    speed_profile, results["S2_bus_speeds"], speeds = profile_speeds()
    cap_profile, results["S3_express_capacity"], capacity = profile_capacity()
    sub_profile, results["S4_subway_ridership"], subway = profile_ridership(
        "subway_ridership", "station_complex_id", "S4")
    complexes = pd.read_csv(RAW / "subway_complexes.csv.gz", dtype={"complex_id": str})
    ref_profile = ColumnProfile("S5")
    ref_profile.add(complexes)
    traffic_profile, results["S6_traffic_counts"] = profile_traffic()
    for item in (bus_profile, speed_profile, cap_profile, sub_profile, ref_profile,
                 traffic_profile):
        columns += item.table()

    results["S1_bus_ridership"]["zero_rows_on_routes_with_riders"] = int(
        bus.zero_hours[bus.riders > 0].sum())

    # Full-year join tests.
    routes = bus.rename_axis("route_id").reset_index()
    raw_match = routes.route_id.isin(speeds.index)
    routes["published_id"] = routes.route_id
    routes["route_id"] = fix_route(routes.route_id)
    match = routes.route_id.isin(speeds.index)
    riders = routes.riders.sum()
    unmatched = routes[~match].sort_values("riders", ascending=False)
    sub_match = subway.index.isin(complexes.complex_id)
    results["joins"] = {
        "bus_routes_matched_as_published": int(raw_match.sum()),
        "bus_rider_share_as_published": float(routes.riders[raw_match].sum() / riders),
        "bus_routes_matched_after_fix": int(match.sum()),
        "bus_rider_share_after_fix": float(routes.riders[match].sum() / riders),
        "id_collisions_after_fix": int(routes.route_id.duplicated().sum()),
        "unmatched_routes_with_riders": {
            r.route_id: float(r.riders) for r in unmatched[unmatched.riders > 0].itertuples()},
        "speed_routes_without_ridership": sorted(set(speeds.index) - set(routes.route_id)),
        "capacity_routes_in_both": int(
            (capacity.index.isin(routes.route_id) & capacity.index.isin(speeds.index)).sum()),
        "subway_ids_matched": int(sub_match.sum()),
        "subway_unmatched": {k: float(v) for k, v in subway.riders[~sub_match].items()},
        "complexes_without_ridership": int((~complexes.complex_id.isin(subway.index)).sum()),
        "complexes_without_ridership_not_on_staten_island": complexes.loc[
            ~complexes.complex_id.isin(subway.index) & (complexes.borough != "SI"),
            "display_name"].tolist(),
    }
    results["aggregation_check"] = {
        "bus": check_detail_week("bus", "bus_ridership", "bus_route"),
        "subway": check_detail_week("subway", "subway_ridership", "station_complex_id"),
    }

    routes = routes.set_index("route_id")
    routes["speed_rows"] = speeds["rows"].reindex(routes.index).fillna(0).astype(int)
    routes["capacity_rows"] = capacity.reindex(routes.index).fillna(0).astype(int)
    routes.sort_values("riders", ascending=False).to_csv(OUT / "route_coverage.csv")
    pd.DataFrame(columns).to_csv(OUT / "column_profile.csv", index=False)
    (OUT / "results.json").write_text(json.dumps(results, indent=2), "utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
