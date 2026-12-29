"""Clean express bus capacity (S3) and traffic counts (S6).

Reads data/raw/, plus bus_routes and bus_stops from clean_bus.py, and writes to data/processed/:
    express_load      one row per route, direction, week, day type and hour
    count_sites       one row per counting site (street segment and direction)
    traffic_counts    one row per site, series and 15 minutes
    site_stop_links   bus stops within 250 m of each site

Nothing is dropped silently: every change is written to outputs/cleaning/.
Usage: python python/clean_capacity_traffic.py
"""
import json
from itertools import combinations

import numpy as np
import pandas as pd
from pyproj import Transformer

from common import OUTPUTS, PROCESSED, RAW, SKIPPED_HOUR, QualityLog, save_processed

MIN_TRIPS = 3           # loads based on fewer measured trips are flagged
INTERVALS_PER_DAY = 96  # 24 hours of 15-minute counts
MAX_STEP = pd.Timedelta("1h")  # a recorder that skips a few intervals is still the same recorder
LINK_METRES = 250
METRES_PER_FOOT = 1200 / 3937  # EPSG:2263 uses US survey feet
CLOCK_CHANGES = [20230312, 20231105]
OUTLIER_RATIO = 3       # days 3x above or below the site's own median day
DIRECTIONS = {"NB": "N", "SB": "S", "EB": "E", "WB": "W"}  # as in bus_segments
KEY = ["site_id", "time"]
DAY = ["site_id", "series", "date_key"]


def weighted_load(frame):
    """Average load where each measured bus trip counts once."""
    return (frame.load_percentage * frame.trips_measured).sum() / frame.trips_measured.sum()


def split_series(times):
    """Tell apart two recorders that counted at one site at the same times.

    `times` is in file order. The file stores each recorder in chunks, and a recorder's next
    chunk starts just after its last one ended. Following the chunks rebuilds each recorder.
    Returns 0 or 1 for each row.
    """
    step = times.diff()
    chunk = (~((step > pd.Timedelta(0)) & (step <= MAX_STEP))).cumsum()
    ends, series_of = [], {}
    bounds = times.groupby(chunk).agg(["first", "last"]).sort_values("first")
    for number, first, last in bounds.itertuples():
        follows = [i for i, end in enumerate(ends) if pd.Timedelta(0) < first - end <= MAX_STEP]
        if len(follows) > 1:
            raise SystemExit(f"Two recorders could continue at {first}")
        if follows:
            ends[follows[0]] = last
        else:
            ends.append(last)
        series_of[number] = follows[0] if follows else len(ends) - 1
    if len(ends) > 2:
        raise SystemExit(f"Expected two recorders, found {len(ends)}")
    return chunk.map(series_of)


def number_series(counts):
    """Series 1 is the only one, or the busier one, so the number does not depend on file order."""
    series = pd.Series(1, index=counts.index)
    repeated = counts.site_id[counts.duplicated(KEY)].unique()
    for site in repeated:
        rows = counts[counts.site_id == site]
        found = split_series(rows.time)
        busier = rows.volume.groupby(found).mean().idxmax()
        series[rows.index] = np.where(found == busier, 1, 2)
    return series, repeated


def copied_between_sites(counts, paired):
    """Find paired sites that hold the same recording: every shared time has the same volume."""
    wide = counts[counts.site_id.isin(paired)].pivot(
        index="time", columns=["site_id", "series"], values="volume")
    found = []
    for one, two in combinations(sorted(paired), 2):
        for series in (1, 2):
            both = wide[[(one, series), (two, series)]].dropna()
            if len(both) and (both.iloc[:, 0] == both.iloc[:, 1]).all():
                found.append({"sites": [one, two], "series": series, "identical_times": len(both)})
    return found


def flag_days(counts):
    """A complete day has every interval. An all-zero day has rows but never a vehicle."""
    volume = counts.groupby(DAY).volume
    return volume.transform("size") == INTERVALS_PER_DAY, volume.transform("max") == 0


def uncertain_clock(days):
    """Days from a clock change until that recording ended.

    Every site counted on a change day has exactly 96 intervals, as if its clock never moved.
    Its later times may then be an hour off, until the recorder was taken away.
    """
    date = pd.to_datetime(days.date_key.astype(str))
    recording = days.assign(date=date).sort_values(["site_id", "series", "date"]).groupby(
        ["site_id", "series"]).date.diff().ne(pd.Timedelta("1D")).cumsum()
    found = pd.Series(False, index=days.index)
    for change in CLOCK_CHANGES:
        affected = recording[days.date_key == change]
        found |= recording.isin(affected) & (days.date_key >= change)
    return found


def to_feet(longitude, latitude):
    """Convert longitude and latitude to New York State Plane feet."""
    return Transformer.from_crs(4326, 2263, always_xy=True).transform(longitude, latitude)


def to_degrees(x, y):
    """Convert New York State Plane feet to longitude and latitude."""
    return Transformer.from_crs(2263, 4326, always_xy=True).transform(x, y)


def link_stops(sites, stops):
    """List every stop within LINK_METRES of each site."""
    site_x, site_y = to_feet(sites.longitude.to_numpy(), sites.latitude.to_numpy())
    stop_x, stop_y = to_feet(stops.longitude.to_numpy(), stops.latitude.to_numpy())
    metres = np.hypot(site_x[:, None] - stop_x, site_y[:, None] - stop_y) * METRES_PER_FOOT
    site, stop = np.nonzero(metres <= LINK_METRES)
    return pd.DataFrame({"site_id": sites.site_id.to_numpy()[site],
                         "stop_id": stops.stop_id.to_numpy()[stop],
                         "distance_m": metres[site, stop].round(1)})


def clean_capacity(log, routes):
    """Clean the express load data. Weak evidence is flagged and no row is removed."""
    raw = pd.read_csv(RAW / "express_capacity.csv.gz")
    load = raw.rename(columns={"route": "route_id", "trips_with_apc": "trips_measured"})
    # Convert text dates to keys and use the direction codes of the speed data.
    load["week_start_key"] = pd.to_datetime(load.week).dt.strftime("%Y%m%d").astype("int32")
    load["direction"] = load.direction.map(DIRECTIONS)
    load["is_low_sample"] = load.trips_measured < MIN_TRIPS
    full = load[load.load_percentage >= 1]

    log.check("Express routes missing from bus_routes", 0,
              (~load.route_id.isin(routes.route_id)).sum())
    # The borough must agree with bus_routes before this column can be dropped.
    borough = load.route_id.map(routes.set_index("route_id").borough)
    unclear = borough == "Other"
    log.check("Express rows whose borough disagrees with bus_routes, except 'Other'", 0,
              ((borough != load.borough) & ~unclear).sum())
    log.change("express_load", "Directions NB, SB, EB, WB", "written N, S, E, W", len(load),
               "Matches bus_segments")
    log.change("express_load", "Borough", "column dropped", len(load),
               "bus_routes already holds one borough per route")
    log.change("express_load", "Route with borough 'Other' in bus_routes", "noted only",
               unclear.sum(), "The capacity data says " + ", ".join(load.borough[unclear].unique()))
    log.change("express_load", f"Fewer than {MIN_TRIPS} measured trips", "flagged",
               load.is_low_sample.sum(), "Little evidence behind the load")
    log.change("express_load", "Load of 100%", "noted only", len(full),
               f"All rest on 1 to {full.trips_measured.max()} trips, so all are in the row above")

    key = ["route_id", "direction", "week_start_key", "day_type", "hour"]
    load = load[key + ["load_percentage", "trips_measured", "is_low_sample"]]
    load = load.sort_values(key, ignore_index=True).astype(
        {"hour": "int8", "trips_measured": "int16"})
    # Rows, trips and loads must be the same as before cleaning.
    log.check("Express rows", len(raw), len(load))
    log.check("Measured express trips", raw.trips_with_apc.sum(), load.trips_measured.sum())
    log.check("Load times trips", (raw.load_percentage * raw.trips_with_apc).sum(),
              (load.load_percentage * load.trips_measured).sum(), 1e-9)
    log.check("Repeated express keys", 0, load.duplicated(key).sum())
    log.check("Empty values in express_load", 0, load.isna().sum().sum())
    log.check("Loads outside 0 to 1", 0, (~load.load_percentage.between(0, 1)).sum())
    log.table("express_load", len(raw), raw.shape[1], len(load), load.shape[1])

    reliable = load[~load.is_low_sample]
    example = load[(load.route_id == "SIM1C") & (load.direction == "N") & (load.hour == 7)
                   & (load.day_type == "Weekday")]  # a slot with one of the 100% loads
    return load, {
        "routes_with_borough_other_in_bus_routes": sorted(raw.route[unclear].unique()),
        "example_sim1c_north_07_weekday": {
            "weeks": len(example), "trips": int(example.trips_measured.sum()),
            "highest_load": example.load_percentage.max(),
            "trips_behind_highest": int(example.trips_measured[example.load_percentage.idxmax()]),
            "unweighted": example.load_percentage.mean(), "weighted": weighted_load(example)},
        "mean_load_unweighted": load.load_percentage.mean(),
        "mean_load_weighted": weighted_load(load),
        "mean_load_weighted_without_low_sample": weighted_load(reliable),
        "low_sample_share_of_rows": load.is_low_sample.mean(),
        "low_sample_share_of_trips": 1 - reliable.trips_measured.sum() / load.trips_measured.sum(),
        "highest_load_without_low_sample": reliable.load_percentage.max(),
    }


def clean_traffic(log, stops):
    """Clean the traffic counts, build the site table and link sites to nearby bus stops."""
    raw = pd.read_csv(RAW / "traffic_counts.csv.gz")
    counts = pd.DataFrame({
        "segment_id_dot": raw.segmentid, "direction": raw.direction.map(DIRECTIONS),
        "street": raw.street, "from_street": raw.fromst, "to_street": raw.tost,
        "borough": raw.boro, "wktgeom": raw.wktgeom, "volume": raw.vol, "hour": raw.hh,
        "minute": raw.mm, "time": pd.to_datetime(dict(
            year=raw.yr, month=raw.m, day=raw.d, hour=raw.hh, minute=raw.mm))})
    # The two directions of a street are separate sites.
    counts["site_id"] = counts.segment_id_dot.astype(str) + "-" + counts.direction
    counts["date_key"] = counts.time.dt.strftime("%Y%m%d").astype("int32")
    log.change("traffic_counts, count_sites", "Directions NB, SB, EB, WB", "written N, S, E, W",
               len(counts), "Matches bus_segments")

    # Some sites have two volumes for one time. Separate the two recorders.
    repeated_times = counts.groupby(KEY).ngroups - (~counts.duplicated(KEY, keep=False)).sum()
    same_volume = counts.duplicated(KEY + ["volume"]).sum()
    counts["series"], paired = number_series(counts)
    counts["is_paired_series"] = counts.site_id.isin(paired)
    copies = copied_between_sites(counts, paired)
    counts["is_complete_day"], counts["is_all_zero_day"] = flag_days(counts)
    log.change("traffic_counts", "Two recorders at one site", "split into series 1 and 2, flagged",
               counts.is_paired_series.sum(),
               f"{repeated_times:,} times have two different volumes, so they are not duplicates")
    log.change("traffic_counts", "Extra copies of a recording published at two sites",
               "kept, noted only", sum(c["identical_times"] for c in copies),
               "Included in the row above. Adding the two sites would count vehicles twice")
    log.change("traffic_counts", f"Day without all {INTERVALS_PER_DAY} intervals", "flagged",
               (~counts.is_complete_day).sum(), "A part of a day would bias the daily pattern")
    log.change("traffic_counts", "Day with no vehicle at all", "flagged",
               counts.is_all_zero_day.sum(), "All at one site: a dead counter or a closed street")
    skipped = counts.time.dt.floor("h") == SKIPPED_HOUR
    log.change("traffic_counts", "02:00 on 12 March", "kept, noted only", skipped.sum(),
               "Real vehicles. The recorders probably did not change their clocks")

    # Look at whole days: complete, all zero, or with an uncertain clock.
    days = counts.groupby(DAY).agg(
        volume=("volume", "sum"), paired=("is_paired_series", "first"),
        complete=("is_complete_day", "first"), zero=("is_all_zero_day", "first")).reset_index()
    days["clock"] = uncertain_clock(days)
    log.change("traffic_counts", "Days after a clock change, same recording",
               "kept, leave out of Q9", counts.merge(days[days.clock], on=DAY).shape[0],
               "The recorder's clock may be an hour off")
    usable = days[days.complete & ~days.zero]
    ratio = usable.volume / usable.groupby(["site_id", "series"]).volume.transform("median")
    log.change("traffic_counts", f"Complete day over {OUTLIER_RATIO}x from the site's median day",
               "noted only", ((ratio > OUTLIER_RATIO) | (ratio < 1 / OUTLIER_RATIO)).sum(),
               "Checked for unusual days")

    # Days that can be used for question Q9.
    ready = days.complete & ~days.zero & ~days.paired & ~days.clock

    place = ["segment_id_dot", "direction", "street", "from_street", "to_street", "borough"]
    sites = counts[["site_id"] + place + ["wktgeom"]].drop_duplicates()
    log.check("Sites with more than one street, borough or location", 0,
              sites.site_id.duplicated().sum())
    # Read the position from text and convert feet to degrees.
    points = sites.wktgeom.str.extract(r"^POINT \((\S+) (\S+)\)$").astype(float)
    sites["longitude"], sites["latitude"] = to_degrees(points[0].to_numpy(), points[1].to_numpy())
    sites = sites[["site_id"] + place + ["latitude", "longitude"]]
    sites = sites.sort_values(["segment_id_dot", "direction"], ignore_index=True)
    log.change("count_sites", "New York State Plane feet (EPSG:2263)",
               "converted to latitude and longitude", len(sites), "Needed for maps and distances")
    log.check("Empty values in count_sites", 0, sites.isna().sum().sum())
    located = stops[stops.has_location]
    inside = (sites.latitude.between(located.latitude.min(), located.latitude.max())
              & sites.longitude.between(located.longitude.min(), located.longitude.max()))
    log.check("Sites outside the area covered by bus stops", 0, (~inside).sum())

    # The sources share no code, so link sites and stops by distance.
    links = link_stops(sites, located)
    unlinked = ~sites.site_id.isin(links.site_id)
    log.change("site_stop_links", f"Site without a bus stop within {LINK_METRES} m",
               "kept, no link", unlinked.sum(), "No timepoint stop is near")
    log.check("Repeated site and stop links", 0, links.duplicated(["site_id", "stop_id"]).sum())

    key = ["site_id", "series", "date_key", "hour", "minute"]
    table = counts[key + ["volume", "is_paired_series", "is_complete_day", "is_all_zero_day"]]
    table = table.sort_values(key, ignore_index=True).astype(
        {"series": "int8", "hour": "int8", "minute": "int8", "volume": "int32"})
    # Rows and vehicles must be the same as before cleaning.
    log.check("Traffic rows", len(raw), len(table))
    log.check("Vehicles counted", raw.vol.sum(), table.volume.sum())
    log.check("Repeated traffic keys", 0, table.duplicated(key).sum())
    log.check("Empty values in traffic_counts", 0, table.isna().sum().sum())
    log.table("traffic_counts", len(raw), raw.shape[1], len(table), table.shape[1])

    # Compare the two recorders at each of these sites.
    pairs = []
    for site in sorted(paired):
        wide = counts[counts.site_id == site].pivot(index="time", columns="series", values="volume")
        both = wide.dropna()
        pairs.append({"site_id": site, "rows_series_1": int(wide[1].count()),
                      "rows_series_2": int(wide[2].count()), "times_with_both": len(both),
                      "mean_volume_series_1": both[1].mean(),
                      "mean_volume_series_2": both[2].mean(),
                      "correlation": both[1].corr(both[2])})
    return table, sites, links, {
        "sites": len(sites), "segments": int(sites.segment_id_dot.nunique()),
        "repeated_times": int(repeated_times),
        "repeated_times_with_same_volume": int(same_volume), "paired_sites": pairs,
        "copied_between_sites": copies,
        "series_days": len(days), "complete_series_days": int(days.complete.sum()),
        "site_days": len(days.drop_duplicates(["site_id", "date_key"])),
        "complete_site_days": len(days[days.complete].drop_duplicates(["site_id", "date_key"])),
        "all_zero_series_days": int(days.zero.sum()),
        "all_zero_days_that_look_complete": int((days.zero & days.complete).sum()),
        "all_zero_sites": sorted(days.site_id[days.zero].unique()),
        "days_ready_for_q9": int(ready.sum()),
        "sites_ready_for_q9": int(days.site_id[ready].nunique()),
        "uncertain_clock_days": days[days.clock].groupby("site_id").date_key.apply(list).to_dict(),
        "linked_sites": int((~unlinked).sum()), "linked_stops": int(links.stop_id.nunique()),
        "sites_counted_at_the_missing_hour": sorted(counts.site_id[skipped].unique()),
    }


def main():
    """Run both cleaning steps, then save the tables, the changes and the main figures."""
    for name in ("bus_routes", "bus_stops"):
        if not (PROCESSED / f"{name}.parquet").exists():
            raise SystemExit(f"{name} is missing. Run clean_bus.py first.")
    log = QualityLog("capacity_traffic")
    load, capacity_results = clean_capacity(log, pd.read_parquet(PROCESSED / "bus_routes.parquet"))
    counts, sites, links, traffic_results = clean_traffic(
        log, pd.read_parquet(PROCESSED / "bus_stops.parquet"))
    for name, frame in (("express_load", load), ("count_sites", sites),
                        ("traffic_counts", counts), ("site_stop_links", links)):
        save_processed(frame, name)
    log.save()
    results = {"capacity": capacity_results, "traffic": traffic_results}
    (OUTPUTS / "cleaning" / "capacity_traffic_results.json").write_text(
        json.dumps(results, indent=2), "utf-8")
    print(f"{len(log.checks)} checks passed")


if __name__ == "__main__":
    main()
