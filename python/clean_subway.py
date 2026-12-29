"""Clean subway ridership (S4) and subway stations (S5).

Reads data/raw/ and writes these tables to data/processed/:
    station_complexes     one row per station complex, plus the two tram stations
    subway_ridership      one row per station, date and hour
    station_hourly_share  each station's weekday riders by hour, as shares (for Q8)

Nothing is changed silently: every change is written to outputs/cleaning/.
outputs/cleaning/subway_gap_limits.csv shows how the gap limit affects the results.
Usage: python python/clean_subway.py
"""
import pandas as pd

from common import (OUTPUTS, RAW, SKIPPED_HOUR, QualityLog, build_calendar, raw_files,
                    save_processed)

GAP_LIMIT = 6                   # hours: shorter gaps are quiet hours, longer ones may be closures
TESTED_LIMITS = [3, 6, 12]
BUSY_HOUR = 100                 # riders: a gap in an hour this busy may be a short closure
TOP_STATIONS = 20
BOROUGHS = {"M": "Manhattan", "Bx": "Bronx", "Bk": "Brooklyn", "Q": "Queens",
            "SI": "Staten Island"}
KEY = ["complex_id", "timestamp"]


def missing_hours(present):
    """List every missing station-hour with the length of the gap it belongs to.

    `present` has one row per hour and one True/False column per station.
    """
    parts = []
    for station in present.columns:
        missing = ~present[station]
        run = present[station].cumsum()  # stays the same all through one gap
        length = missing.groupby(run).transform("sum")
        parts.append(pd.DataFrame({"complex_id": station, "timestamp": missing.index[missing],
                                   "gap_hours": length[missing].to_numpy()}))
    return pd.concat(parts, ignore_index=True)


def hourly_share(weekday_rows):
    """Average weekday riders per station, and each hour's share of them.

    Each hour is averaged over the days that have a row. Dividing by every weekday
    instead would count a closed station as one with no riders.
    """
    mean = weekday_rows.pivot_table(index="complex_id", columns="hour", values="ridership",
                                    aggfunc="mean")
    if mean.shape[1] != 24 or mean.isna().any(axis=None):
        raise SystemExit("A station has an hour with no weekday data at all")
    per_day = mean.sum(axis=1)
    share = mean.div(per_day, axis=0).add_prefix("hour_")
    share.columns.name = None
    share.insert(0, "weekday_riders_per_day", per_day)
    return share


def fix_negative_transfers(transfers):
    """A count of people cannot be below zero."""
    return transfers.clip(lower=0)


def clean_stations(log, ridership_ids):
    """Build the station table: full borough names, two added tram stations and a ridership flag."""
    raw = pd.read_csv(RAW / "subway_complexes.csv.gz", dtype={"complex_id": str})
    stations = pd.DataFrame({
        "complex_id": raw.complex_id,
        "name": raw.display_name,  # stop_name is not unique: several stations are "86 St"
        "borough": raw.borough.map(BOROUGHS),
        "latitude": raw.latitude, "longitude": raw.longitude,
        "routes": raw.daytime_routes.str.split().str.join(", "),
        "mode": "subway"})
    log.change("station_complexes", "Borough codes M, Bx, Bk, Q, SI", "written in full",
               len(stations), "Matches the borough names in the bus tables")

    # The station file has no trams, so take them from the full-detail week.
    detail = pd.concat([pd.read_csv(path, dtype={"station_complex_id": str}, usecols=[
        "transit_mode", "station_complex_id", "station_complex", "borough", "latitude",
        "longitude"]).query("transit_mode == 'tram'")
        for path in sorted((RAW / "detail_week").glob("subway_*.csv.gz"))])
    trams = detail.drop_duplicates().rename(
        columns={"station_complex_id": "complex_id", "station_complex": "name"}).assign(
        routes="Tram", mode="tram")[stations.columns]
    log.change("station_complexes", "TRAM1 and TRAM2 missing from the stations file", "added",
               len(trams), "Names and coordinates come from the full-detail week")

    stations = pd.concat([stations, trams], ignore_index=True)
    # Keep stations without ridership and flag them.
    stations["has_ridership"] = stations.complex_id.isin(ridership_ids)
    without = stations[~stations.has_ridership]
    log.change("station_complexes", "Staten Island Railway stations", "mode = subway",
               (stations.routes == "SIR").sum(), "Agreed modes are subway and tram. Routes says SIR")
    log.change("station_complexes", "Station columns the project does not use", "dropped",
               len(raw), "Such as accessibility notes and structure type")
    log.change("station_complexes", "Station without ridership", "flagged", len(without),
               "All on Staten Island. Kept so that the station list is complete")
    log.check("Stations without ridership outside Staten Island", 0,
              (without.borough != "Staten Island").sum())
    log.check("Stations: before + trams = after", len(raw) + 2, len(stations))
    log.check("Repeated station ids", 0, stations.complex_id.duplicated().sum())
    log.check("Empty values in stations", 0, stations.isna().sum().sum())
    log.check("Ridership ids missing from stations", 0,
              len(set(ridership_ids) - set(stations.complex_id)))
    log.table("station_complexes", len(raw), raw.shape[1], len(stations), stations.shape[1])
    return stations


def read_ridership():
    """Read all weekly files with the right data types. Station IDs are text because of TRAM1."""
    frame = pd.concat([pd.read_csv(path, dtype={"station_complex_id": str}).astype(
        {"ridership": "int32", "transfers": "int32"}) for path in raw_files("subway_ridership")],
        ignore_index=True)
    columns_before = frame.shape[1]
    frame["timestamp"] = pd.to_datetime(frame.transit_timestamp)
    frame = frame.rename(columns={"station_complex_id": "complex_id"})
    return frame[KEY + ["ridership", "transfers"]], columns_before


def usual_riders(frame, hours):
    """Median riders at the same station, day of week and hour, for each row of `hours`."""
    slot = ["complex_id", "day", "hour"]
    frame, hours = (table.assign(day=table.timestamp.dt.day_of_week, hour=table.timestamp.dt.hour)
                    for table in (frame, hours))
    median = frame.groupby(slot).ridership.median().rename("usual")
    return hours.join(median, on=slot).usual


def compare_limits(weekday_rows, weekday_gaps, gaps):
    """Show how much the results change with other gap limits."""
    shares = {}
    for limit in TESTED_LIMITS:
        filled = weekday_gaps[weekday_gaps.gap_hours <= limit].assign(ridership=0)
        shares[limit] = hourly_share(pd.concat([weekday_rows, filled])[
            ["complex_id", "hour", "ridership"]])
    base = shares[GAP_LIMIT]
    top = set(base.weekday_riders_per_day.nlargest(TOP_STATIONS).index)
    night = [f"hour_{hour}" for hour in range(5)]
    rows = []
    for limit, share in shares.items():
        change = (share.weekday_riders_per_day / base.weekday_riders_per_day - 1) * 100
        riders = share[night].mul(share.weekday_riders_per_day, axis=0).to_numpy().sum()
        filled = gaps[gaps.gap_hours <= limit]
        rows.append({
            "gap_limit_hours": limit,
            "station_hours_filled": len(filled),
            "filled_hours_usually_busy": int((filled.usual >= BUSY_HOUR).sum()),
            "usual_riders_in_filled_hours": round(filled.usual.sum()),
            "weekday_riders_per_day": round(share.weekday_riders_per_day.sum()),
            "night_riders_per_weekday": round(riders),
            "median_station_change_pct": round(change.abs().median(), 3),
            "largest_station_change_pct": round(change.loc[change.abs().idxmax()], 2),
            "most_changed_station": change.abs().idxmax() if limit != GAP_LIMIT else "",
            "largest_share_change_points": round(
                (share - base).drop(columns="weekday_riders_per_day").abs().max(axis=None) * 100, 3),
            f"top_{TOP_STATIONS}_stations_replaced": len(
                top - set(share.weekday_riders_per_day.nlargest(TOP_STATIONS).index)),
        })
    return pd.DataFrame(rows)


def clean_ridership(log, calendar):
    """Fix negative transfers, fill short gaps with zero and leave long gaps missing."""
    frame, columns_before = read_ridership()
    rows_before, riders_before = len(frame), int(frame.ridership.sum())
    transfers_before = int(frame.transfers.sum())
    log.check("Rows at 02:00 on 12 March before cleaning", 0,
              frame.timestamp.eq(SKIPPED_HOUR).sum())

    # A count cannot be negative.
    negative = frame.transfers[frame.transfers < 0]
    frame["transfers"] = fix_negative_transfers(frame.transfers)
    log.change("subway_ridership", "Negative transfers", "set to zero", len(negative),
               "A count cannot be negative. All at station 204 on 21 December, 10:00 to 12:00. "
               f"Total transfers: {transfers_before:,} before, {frame.transfers.sum():,} after")

    log.change("subway_ridership", "Published transit_mode", "column dropped", rows_before,
               "It depends only on the station, so mode is kept in station_complexes")

    # Build a grid of every station and hour to find the missing rows.
    hours = pd.date_range(calendar.date.iloc[0], periods=len(calendar) * 24, freq="h")
    hours = hours[hours != SKIPPED_HOUR]
    present = frame.assign(present=True).pivot(
        index="timestamp", columns="complex_id", values="present").reindex(hours).notna()
    gaps = missing_hours(present)
    gaps["usual"] = usual_riders(frame, gaps)
    # Short gaps mean no riders. Long gaps may be closures, so they stay missing.
    short = gaps.gap_hours <= GAP_LIMIT
    log.change("subway_ridership", f"Gap of up to {GAP_LIMIT} hours", "filled with zero, is_filled",
               short.sum(), "The source leaves out hours with no riders")
    log.change("subway_ridership", f"Filled hour that usually has {BUSY_HOUR}+ riders",
               "noted only", (short & (gaps.usual >= BUSY_HOUR)).sum(),
               "May be a short closure, not a quiet hour. Included in the row above")
    log.change("subway_ridership", f"Gap of more than {GAP_LIMIT} hours", "left missing",
               (~short).sum(), "The station may have been closed")

    # Add the short gaps as rows with zero riders.
    filled = gaps.loc[short, KEY].assign(ridership=0, transfers=0, is_filled=True)
    frame = pd.concat([frame.assign(is_filled=False), filled], ignore_index=True)
    for table in (frame, gaps):
        table["date_key"] = table.timestamp.dt.strftime("%Y%m%d").astype("int32")
        table["hour"] = table.timestamp.dt.hour.astype("int8")

    # Riders must not change, and every station-hour must be accounted for.
    log.check("Subway riders", riders_before, frame.ridership.sum())
    log.check("Subway transfers: before + negatives set to zero = after",
              transfers_before - negative.sum(), frame.transfers.sum())
    log.check("Ridership rows: before + filled = after", rows_before + short.sum(), len(frame))
    log.check("All station-hours = rows after + left missing", present.size,
              len(frame) + (~short).sum())
    log.check("Rows at 02:00 on 12 March after cleaning", 0, frame.timestamp.eq(SKIPPED_HOUR).sum())
    log.check("Repeated ridership keys", 0, frame.duplicated(["complex_id", "date_key", "hour"]).sum())

    # Normalise: each hour as a share of the station's weekday riders.
    weekday = calendar.date_key[calendar.day_type == "Weekday"]
    rows, weekday_gaps = (t[t.date_key.isin(weekday)] for t in (frame, gaps))
    share = hourly_share(rows)
    limits = compare_limits(rows[~rows.is_filled], weekday_gaps, gaps)
    log.check("Stations whose hourly shares do not add to 1", 0,
              (share.drop(columns="weekday_riders_per_day").sum(axis=1).sub(1).abs() > 1e-9).sum())

    frame = frame[["complex_id", "date_key", "hour", "ridership", "transfers", "is_filled"]]
    frame = frame.sort_values(["complex_id", "date_key", "hour"], ignore_index=True).astype(
        {"ridership": "int32", "transfers": "int32"})
    log.table("subway_ridership", rows_before, columns_before, len(frame), frame.shape[1])
    return frame, share.reset_index(), limits


def main():
    """Run both cleaning steps, then save the tables, the changes and the test of the gap limit."""
    log = QualityLog("subway")
    ridership, share, limits = clean_ridership(log, build_calendar())
    stations = clean_stations(log, ridership.complex_id.unique())
    for name, frame in (("station_complexes", stations), ("subway_ridership", ridership),
                        ("station_hourly_share", share)):
        save_processed(frame, name)
    log.save()
    limits.to_csv(OUTPUTS / "cleaning" / "subway_gap_limits.csv", index=False)
    print(limits.T.to_string(header=False))
    print(f"{len(log.checks)} checks passed")


if __name__ == "__main__":
    main()
