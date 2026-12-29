"""Clean bus ridership (S1) and bus speeds (S2).

Reads data/raw/ and writes these tables to data/processed/:
    calendar            one row per date
    bus_routes          one row per route, with borough and primary route type
    bus_stops           one row per timepoint stop
    bus_segments        one row per route, direction, route type and stop pair
    bus_segment_speeds  one row per segment, month, day of week and hour
    bus_ridership       one row per route, date and hour
    bus_route_profile   ridership and speed joined at route, month, day of week, hour
    bus_hourly_share    each route's weekday riders by hour, as shares (for Q8)

Nothing is dropped silently: every change is written to outputs/cleaning/.
Usage: python python/clean_bus.py
"""
import numpy as np
import pandas as pd

from common import (OUTPUTS, PERIOD_BY_HOUR, SKIPPED_HOUR, WEEKDAYS, QualityLog, build_calendar,
                    fix_route, raw_files, save_processed)

SEGMENT = ["route_id", "direction", "route_type", "from_stop_id", "to_stop_id"]
SLOT = ["month", "day_number", "hour"]  # when a speed row applies
MIN_TRIPS = 5          # speeds based on fewer trips are flagged
SPEED_TOLERANCE = 0.01  # published speed may differ from distance / time by 1%
OUTLIER_RATIO = 3      # flag speeds 3x above or below the segment's own median

SPEED_NAMES = {"hour_of_day": "hour", "timepoint_stop_id": "from_stop_id",
               "next_timepoint_stop_id": "to_stop_id", "bus_trip_count": "trips",
               "road_distance": "miles", "average_travel_time": "minutes",
               "average_road_speed": "published_mph"}


def combine_split_speeds(frame):
    """Combine rows that describe parts of the same segment and hour.

    Speed is total distance over total time. Averaging the speeds would be wrong.
    """
    work = frame.assign(
        total_miles=frame.miles * frame.trips, total_minutes=frame.minutes * frame.trips,
        mismatch=~np.isclose(frame.miles / (frame.minutes / 60), frame.published_mph,
                             rtol=SPEED_TOLERANCE))
    out = work.groupby(SEGMENT + SLOT, as_index=False).agg(
        trips=("trips", "sum"), total_miles=("total_miles", "sum"),
        total_minutes=("total_minutes", "sum"), source_rows=("trips", "size"),
        is_speed_mismatch=("mismatch", "any"))
    out["speed_mph"] = out.total_miles / (out.total_minutes / 60)
    return out


def flag_outliers(speeds):
    """Flag speeds far from the same segment's median. Rows are kept."""
    ratio = speeds.speed_mph / speeds.groupby("segment_id").speed_mph.transform("median")
    return (ratio > OUTLIER_RATIO) | (ratio < 1 / OUTLIER_RATIO)


def service_status(ridership, bus_seen):
    """Explain each hour using the bus trips recorded in the speed data."""
    return np.select(
        [(ridership > 0) & bus_seen, (ridership == 0) & bus_seen, ridership > 0],
        ["served", "no_riders", "riders_without_speed_data"], default="no_service_seen")


def clean_speeds(log):
    """Clean the speed data one month at a time and build the segment, stop and route tables."""
    segments, parts, stops, type_trips, boroughs = None, [], [], [], []
    before = {"rows": 0, "trips": 0, "miles": 0.0, "minutes": 0.0}
    split_rows = 0
    for path in raw_files("bus_speeds"):
        raw = pd.read_csv(path)
        columns_before = raw.shape[1]
        # Collect stop names and boroughs, which the source repeats in every row.
        for end in ("timepoint", "next_timepoint"):
            stops.append(raw[[f"{end}_stop_id", f"{end}_stop_name", f"{end}_stop_latitude",
                              f"{end}_stop_longitude"]]
                         .set_axis(["stop_id", "stop_name", "latitude", "longitude"], axis=1)
                         .drop_duplicates())
        boroughs.append(raw[["route_id", "borough"]].drop_duplicates())
        frame = raw.rename(columns=SPEED_NAMES)
        # Days have an order, so encode Monday to Sunday as 1 to 7.
        frame["day_number"] = frame.day_of_week.map(
            {day: i for i, day in enumerate(WEEKDAYS, 1)})
        if frame.day_number.isna().any():
            raise SystemExit(f"Unknown day of week in {path.name}")
        # Remember the totals, to prove later that nothing was lost.
        before["rows"] += len(frame)
        before["trips"] += int(frame.trips.sum())
        before["miles"] += float((frame.miles * frame.trips).sum())
        before["minutes"] += float((frame.minutes * frame.trips).sum())
        type_trips.append(frame.groupby(["route_id", "route_type"], as_index=False).trips.sum())

        # Combine split rows and give every segment a short number.
        merged = combine_split_speeds(frame)
        split_rows += len(frame) - len(merged)
        new = merged[SEGMENT].drop_duplicates()
        if segments is None:
            segments = new.reset_index(drop=True)
        else:  # keep ids already given, add unseen segments at the end
            segments = pd.concat([segments, new]).drop_duplicates(ignore_index=True)
        ids = segments.assign(segment_id=np.arange(1, len(segments) + 1, dtype="int32"))
        merged = merged.merge(ids, on=SEGMENT, validate="many_to_one")
        parts.append(merged.drop(columns=SEGMENT).astype({
            "month": "int8", "day_number": "int8", "hour": "int8", "trips": "int32",
            "source_rows": "int8"}))

    speeds = pd.concat(parts, ignore_index=True)
    del parts
    # Doubtful rows are flagged and kept.
    speeds["is_low_sample"] = speeds.trips < MIN_TRIPS
    speeds["is_outlier"] = flag_outliers(speeds)

    # Trips, miles and minutes must be the same as before cleaning.
    log.check("Bus trips in speed data", before["trips"], speeds.trips.sum())
    log.check("Bus miles in speed data", before["miles"], speeds.total_miles.sum(), 1e-9)
    log.check("Bus minutes in speed data", before["minutes"], speeds.total_minutes.sum(), 1e-9)
    log.check("Speed rows: before = after + combined", before["rows"], len(speeds) + split_rows)
    log.check("Repeated speed keys", 0, speeds.duplicated(["segment_id"] + SLOT).sum())
    log.change("bus_segment_speeds", "Split rows for one segment and hour", "combined",
               split_rows, "Parts of one hour, weighted by trips. Not double counts")
    log.change("bus_segment_speeds", "Published timestamp", "column dropped", before["rows"],
               "Disagrees with the day of week. Month, day and hour are kept")
    log.change("bus_segment_speeds", "Published speed is not distance / time", "flagged",
               speeds.is_speed_mismatch.sum(), "Speed is recalculated for every row")
    log.change("bus_segment_speeds", f"Fewer than {MIN_TRIPS} trips", "flagged",
               speeds.is_low_sample.sum(), "Little evidence behind the speed")
    log.change("bus_segment_speeds", f"More than {OUTLIER_RATIO}x from segment median",
               "flagged", speeds.is_outlier.sum(), "Unusual but possible, so kept")

    # One table row per stop, tidy names, unknown coordinates left empty.
    stops = pd.concat(stops)
    stops["stop_name"] = stops.stop_name.str.replace(r"\s+", " ", regex=True).str.strip() \
        .str.replace(" /", "/", regex=False)
    stops = stops.drop_duplicates().sort_values("stop_id", ignore_index=True)
    log.check("Repeated stop ids", 0, stops.stop_id.duplicated().sum())
    stops["has_location"] = stops.latitude.notna() & stops.longitude.notna()
    log.change("bus_stops", "Stop without name or coordinates", "flagged",
               (~stops.has_location).sum(), "Not available anywhere in the source")

    # Average length of each segment, weighted by trips.
    distance = speeds.groupby("segment_id")[["total_miles", "trips"]].sum()
    segments = segments.assign(segment_id=np.arange(1, len(segments) + 1, dtype="int32"))
    segments["miles"] = segments.segment_id.map(distance.total_miles / distance.trips)
    segments = segments[["segment_id"] + SEGMENT + ["miles"]]

    # A route can have several types. Its main type is the one with most trips.
    types = pd.concat(type_trips).groupby(["route_id", "route_type"], as_index=False).trips.sum()
    types["share"] = types.trips / types.groupby("route_id").trips.transform("sum")
    types = types.sort_values(["route_id", "trips"], ascending=[True, False])
    routes = types.groupby("route_id").agg(
        primary_route_type=("route_type", "first"), primary_type_share=("share", "first"),
        route_types=("route_type", lambda s: ", ".join(sorted(s))))
    borough = pd.concat(boroughs).drop_duplicates().set_index("route_id").borough
    log.check("Routes with more than one borough", 0, borough.index.duplicated().sum())
    routes["borough"] = borough
    log.table("bus_segment_speeds", before["rows"], columns_before, len(speeds),
              speeds.shape[1])
    return speeds, segments, stops, routes.reset_index()


def clean_ridership(log, calendar, speeds, segments, routes):
    """Clean the ridership data, label its zeros, join it to speeds and calculate hourly shares."""
    # Months, weekdays and hours in which a bus was recorded on each route.
    route_of = segments.set_index("segment_id").route_id
    seen = speeds[["segment_id"] + SLOT].assign(route_id=speeds.segment_id.map(route_of))
    seen = seen[["route_id"] + SLOT].drop_duplicates().assign(bus_seen=True)

    raw = pd.concat([pd.read_csv(p, dtype={"bus_route": str}).astype(
        {"ridership": "int32", "transfers": "int32", "bus_route": "category"})
        for p in raw_files("bus_ridership")], ignore_index=True)
    raw["bus_route"] = raw.bus_route.astype("category")
    rows_before, columns_before = raw.shape
    riders_before, transfers_before = int(raw.ridership.sum()), int(raw.transfers.sum())

    # Make the route codes match the speed data (Q06 becomes Q6).
    published = pd.Series(raw.bus_route.cat.categories.astype(str))
    renamed = dict(zip(published, fix_route(published)))
    changed = [old for old, new in renamed.items() if old != new]
    log.check("Route codes that clash after renaming", 0,
              len(published) - len(set(renamed.values())))
    log.change("bus_ridership", f"Route codes {', '.join(changed)}", "renamed",
               raw.bus_route.isin(changed).sum(), "Speed data writes them without the zero")
    # Remove route codes without any rider, and the hour skipped by the clock change.
    totals = raw.groupby("bus_route", observed=True).ridership.sum()
    unused = totals.index[totals == 0]
    is_unused = raw.bus_route.isin(unused)
    log.change("bus_ridership", f"{len(unused)} route codes with no riders in 2023",
               "removed", is_unused.sum(), "Listed in bus_unused_routes.csv")
    raw["timestamp"] = pd.to_datetime(raw.transit_timestamp)
    is_skipped = raw.timestamp.eq(SKIPPED_HOUR) & ~is_unused
    log.change("bus_ridership", "02:00 on 12 March", "removed", is_skipped.sum(),
               "This hour did not exist: clocks moved forward")
    frame = raw.loc[~is_unused & ~is_skipped].copy()
    del raw
    # Turn the text timestamp into a date and an hour, then add the calendar.
    frame["route_id"] = frame.bus_route.astype(str).map(renamed)
    frame["date"] = frame.timestamp.dt.normalize()
    frame["hour"] = frame.timestamp.dt.hour.astype("int8")
    frame = frame.merge(calendar[["date", "date_key", "month", "day_number"]], on="date",
                        validate="many_to_one")
    # Separate true zeros from hours without service.
    frame = frame.merge(seen, on=["route_id"] + SLOT, how="left", validate="many_to_one")
    frame["service_status"] = service_status(frame.ridership, frame.bus_seen.notna())
    for status, reason in (
            ("no_riders", "Buses ran in this month, weekday and hour, but nobody boarded"),
            ("no_service_seen", "No bus trips recorded, so the zero is probably filler"),
            ("riders_without_speed_data", "Riders exist but speed data has no trips")):
        log.change("bus_ridership", f"service_status = {status}", "flagged",
                   (frame.service_status == status).sum(), reason)

    # Riders and transfers must be the same as before cleaning.
    log.check("Bus riders", riders_before, frame.ridership.sum())
    log.check("Bus transfers", transfers_before, frame.transfers.sum())
    log.check("Ridership rows: before = after + removed", rows_before,
              len(frame) + is_unused.sum() + is_skipped.sum())
    log.check("Repeated ridership keys", 0, frame.duplicated(["route_id", "date_key", "hour"]).sum())

    # Add yearly riders to the routes. A route without speed data stays, as Unknown.
    riders = frame.groupby("route_id").ridership.sum()
    routes = routes.merge(riders.rename("riders_2023"), on="route_id", how="outer")
    routes["primary_route_type"] = routes.primary_route_type.fillna("Unknown")
    routes["borough"] = routes.borough.fillna("Unknown")
    log.change("bus_routes", "Route missing from speed data", "marked Unknown",
               (routes.borough == "Unknown").sum(), "BX18 had riders in January only")

    # A joined table at the most detailed level both sources share.
    groups = frame.groupby(["route_id"] + SLOT)
    profile = groups.agg(days=("date_key", "nunique"), riders=("ridership", "sum")).reset_index()
    profile["riders_per_day"] = profile.riders / profile.days
    speed = speeds.assign(route_id=speeds.segment_id.map(route_of)).groupby(
        ["route_id"] + SLOT, as_index=False)[["total_miles", "total_minutes"]].sum()
    speed["speed_mph"] = speed.total_miles / (speed.total_minutes / 60)
    profile = profile.merge(speed.drop(columns=["total_miles", "total_minutes"]),
                            on=["route_id"] + SLOT, how="left", validate="one_to_one")
    profile["time_period"] = profile.hour.map(PERIOD_BY_HOUR)
    log.check("Riders after joining to speeds", riders_before, profile.riders.sum())

    # Normalisation: each hour as a share of the route's weekday riders.
    weekday = calendar.date_key[calendar.day_type == "Weekday"]
    share = frame[frame.date_key.isin(weekday)].pivot_table(
        index="route_id", columns="hour", values="ridership", aggfunc="sum", observed=True)
    share = share[share.sum(axis=1) > 0]
    per_day = share.sum(axis=1) / len(weekday)
    share = share.div(share.sum(axis=1), axis=0).add_prefix("hour_")
    share.columns.name = None
    share.insert(0, "weekday_riders_per_day", per_day)

    frame = frame[["route_id", "date_key", "hour", "ridership", "transfers", "service_status"]]
    frame = frame.sort_values(["route_id", "date_key", "hour"], ignore_index=True)
    log.table("bus_ridership", rows_before, columns_before, len(frame), frame.shape[1])
    return frame, routes, profile, share.reset_index(), unused


def main():
    """Run both cleaning steps, then save the tables and the record of changes."""
    log = QualityLog("bus")
    calendar = build_calendar()
    speeds, segments, stops, routes = clean_speeds(log)
    ridership, routes, profile, share, unused = clean_ridership(
        log, calendar, speeds, segments, routes)
    for name, frame in (("calendar", calendar), ("bus_routes", routes), ("bus_stops", stops),
                        ("bus_segments", segments), ("bus_segment_speeds", speeds),
                        ("bus_ridership", ridership), ("bus_route_profile", profile),
                        ("bus_hourly_share", share)):
        save_processed(frame, name)
    log.save()
    pd.Series(unused.astype(str), name="route_id").to_csv(
        OUTPUTS / "cleaning" / "bus_unused_routes.csv", index=False)
    print(f"{len(log.checks)} checks passed")


if __name__ == "__main__":
    main()
