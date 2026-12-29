"""Download the six project sources for 2023 into data/raw/.

Each file is the portal's CSV response, unchanged apart from gzip compression.
data/raw/manifest.json records the exact query, row count, checksum and time
for every file. Finished files are skipped, so the script can be re-run safely.

Usage:
    python python/download_data.py              # everything
    python python/download_data.py --only S3 S5 # chosen sources
"""
import argparse
import csv
import gzip
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
MANIFEST = RAW / "manifest.json"
STATE = "data.ny.gov"
CITY = "data.cityofnewyork.us"
YEAR = 2023
ROW_LIMIT = 3_000_000  # the API returns only 1,000 rows unless a limit is given
DETAIL_WEEK = (date(2023, 5, 8), date(2023, 5, 15))  # used to validate aggregation

SPEED_COLUMNS = (
    "year, month, timestamp, day_of_week, hour_of_day, route_id, direction, borough, "
    "route_type, stop_order, timepoint_stop_id, timepoint_stop_name, "
    "timepoint_stop_latitude, timepoint_stop_longitude, next_timepoint_stop_id, "
    "next_timepoint_stop_name, next_timepoint_stop_latitude, "
    "next_timepoint_stop_longitude, road_distance, average_travel_time, "
    "average_road_speed, bus_trip_count"
)  # the two georeference columns are omitted: they repeat latitude and longitude


def between(start, end):
    """Filter for one period. The end date itself is not included."""
    return (
        f"transit_timestamp >= '{start}T00:00:00' "
        f"AND transit_timestamp < '{end}T00:00:00'"
    )


def weeks(year):
    """Yield (start, end) windows of up to 7 days covering the year."""
    start, stop = date(year, 1, 1), date(year + 1, 1, 1)
    while start < stop:
        end = min(start + timedelta(days=7), stop)
        yield start, end
        start = end


def build_jobs():
    """Return a list of (source, file name, host, dataset id, query)."""
    jobs = []
    for start, end in weeks(YEAR):
        # Fare types are summed by the portal: full detail is ~1.7M rows a week.
        jobs.append(("S1", f"bus_ridership/{start}.csv.gz", STATE, "kv7t-n8in",
                     "SELECT transit_timestamp, bus_route, sum(ridership) AS ridership, "
                     f"sum(transfers) AS transfers WHERE {between(start, end)} "
                     "GROUP BY transit_timestamp, bus_route"))
        jobs.append(("S4", f"subway_ridership/{start}.csv.gz", STATE, "wujg-7c2s",
                     "SELECT transit_timestamp, transit_mode, station_complex_id, "
                     "sum(ridership) AS ridership, sum(transfers) AS transfers "
                     f"WHERE {between(start, end)} "
                     "GROUP BY transit_timestamp, transit_mode, station_complex_id"))
    for month in range(1, 13):
        jobs.append(("S2", f"bus_speeds/{YEAR}-{month:02d}.csv.gz", STATE, "58t6-89vi",
                     f"SELECT {SPEED_COLUMNS} WHERE year={YEAR} AND month={month}"))
    jobs.append(("S3", "express_capacity.csv.gz", STATE, "4tpr-3bvc", "SELECT *"))
    jobs.append(("S5", "subway_complexes.csv.gz", STATE, "5f5g-n3cz", "SELECT *"))
    jobs.append(("S6", "traffic_counts.csv.gz", CITY, "7ym2-wayt",
                 f"SELECT * WHERE yr={YEAR}"))
    # One week at full detail, one file per day, to prove the sums above are right.
    day = DETAIL_WEEK[0]
    while day < DETAIL_WEEK[1]:
        nxt = day + timedelta(days=1)
        for source, name, dataset in (("S1", "bus", "kv7t-n8in"),
                                      ("S4", "subway", "wujg-7c2s")):
            jobs.append((source, f"detail_week/{name}_{day}.csv.gz", STATE, dataset,
                         f"SELECT * WHERE {between(day, nxt)}"))
        day = nxt
    return jobs


def count_rows(path):
    """Count the data rows of a compressed CSV file, without its header."""
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        return sum(1 for _ in csv.reader(handle)) - 1


def fetch(job, attempts=5):
    """Download one file, check it and return its record. Failed downloads are tried again."""
    source, name, host, dataset, query = job
    target = RAW / name
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    full_query = f"{query} LIMIT {ROW_LIMIT}"
    url = f"https://{host}/resource/{dataset}.csv"
    for attempt in range(1, attempts + 1):
        started = time.time()
        try:
            # Save the file in blocks and calculate its checksum at the same time.
            digest = hashlib.sha256()
            with requests.get(url, params={"$query": full_query}, stream=True,
                              timeout=(20, 300)) as response:
                response.raise_for_status()
                with gzip.open(partial, "wb", compresslevel=5) as out:
                    for block in response.iter_content(1 << 20):
                        digest.update(block)
                        out.write(block)
            rows = count_rows(partial)
            # An empty or cut-off file counts as a failure.
            if rows <= 0:
                raise ValueError("empty response")
            if rows >= ROW_LIMIT:
                raise ValueError("row limit reached, result may be cut off")
            partial.replace(target)
            return name, {
                "source": source, "url": url, "query": full_query, "rows": rows,
                "sha256_uncompressed": digest.hexdigest(),
                "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "seconds": round(time.time() - started, 1),
            }
        except (requests.RequestException, OSError, ValueError) as error:
            if attempt == attempts:
                raise RuntimeError(f"{name}: {error}") from error
            time.sleep(5 * 2 ** (attempt - 1))


def main():
    """Download every missing file and record its query, row count and checksum."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", metavar="S1", help="sources to download")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text("utf-8")) if MANIFEST.exists() else {}
    jobs = [j for j in build_jobs()
            if (not args.only or j[0] in args.only)
            and not (j[1] in manifest and (RAW / j[1]).exists())]
    print(f"{len(jobs)} files to download", flush=True)
    failures = []
    with ThreadPoolExecutor(args.workers) as pool:
        futures = [pool.submit(fetch, job) for job in jobs]
        for done, future in enumerate(as_completed(futures), 1):
            try:
                name, record = future.result()
            except RuntimeError as error:
                failures.append(str(error))
                print(f"FAILED {error}", flush=True)
                continue
            manifest[name] = record
            MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True), "utf-8")
            print(f"[{done}/{len(jobs)}] {name}: {record['rows']:,} rows, "
                  f"{record['seconds']}s", flush=True)
    if failures:
        raise SystemExit(f"{len(failures)} files failed. Run the script again to retry.")
    print("All files present.")


if __name__ == "__main__":
    main()
