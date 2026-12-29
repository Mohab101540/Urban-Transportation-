"""Build the MySQL database from the cleaned files and prove that nothing was lost.

1. Reads the connection from .env (copy .env.example and add your password).
2. Runs sql/schema.sql, which deletes and rebuilds the project's 17 tables.
3. Loads every table from its file, parents before children.
4. Compares row counts, empty values and column totals with those files.

The comparison is written to outputs/database/load_check.csv.
Usage: python python/load_database.py            # build, load and compare
       python python/load_database.py --check    # compare only
"""
import argparse
import re
import time
from concurrent.futures import ThreadPoolExecutor

import mysql.connector
import pandas as pd
import pyarrow as pa
import pyarrow.csv
import pyarrow.parquet as pq

from common import OUTPUTS, PROCESSED, ROOT

BATCH = 20_000         # rows sent to MySQL at a time
TOLERANCE = 1e-9       # rounding allowed when adding millions of decimals
ROUNDED = {"latitude": 5e-7, "longitude": 5e-7}  # stored with 6 decimals, about 10 cm

# Tables in one group do not depend on each other, so they can be loaded at the same time.
GROUPS = [
    ["calendar", "bus_routes", "bus_stops", "station_complexes", "count_sites"],
    ["bus_segments"],
    ["bus_segment_speeds", "subway_ridership", "bus_ridership", "bus_route_profile",
     "bus_hourly_share", "station_hourly_share", "express_load", "traffic_counts",
     "site_stop_links", "bus_clusters", "station_clusters"],
]
TABLES = [table for group in GROUPS for table in group]

# The Q8 groups are published as CSV. Their other columns are already in other tables.
CLUSTERS = {"bus_clusters": ("q8_bus_clusters.csv", ["route_id", "cluster"]),
            "station_clusters": ("q8_station_clusters.csv", ["complex_id", "cluster"])}


def source_file(table):
    """Path of the file that fills a table."""
    if table in CLUSTERS:
        return OUTPUTS / "eda" / CLUSTERS[table][0]
    return PROCESSED / f"{table}.parquet"


def read_source(table):
    """Read the source file of a table. IDs stay text."""
    if table not in CLUSTERS:
        return pq.read_table(source_file(table))
    columns = CLUSTERS[table][1]
    return pa.csv.read_csv(source_file(table), convert_options=pa.csv.ConvertOptions(
        include_columns=columns, column_types={name: pa.string() for name in columns}))


def read_settings(path=ROOT / ".env"):
    """Read the database login from the local .env file, which Git ignores."""
    if not path.exists():
        raise SystemExit("No .env file. Copy .env.example to .env and add your password.")
    lines = [line.strip() for line in path.read_text("utf-8").splitlines()]
    settings = dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))
    missing = [name for name in ("HOST", "PORT", "USER", "PASSWORD", "DATABASE")
               if not settings.get(f"MYSQL_{name}")]
    if missing:
        raise SystemExit(f"Fill in {', '.join(f'MYSQL_{name}' for name in missing)} in .env")
    settings["MYSQL_PORT"] = int(settings["MYSQL_PORT"])
    return {name: settings[f"MYSQL_{name.upper()}"]
            for name in ("host", "port", "user", "password", "database")}


def connect():
    """Open a connection to the project database."""
    try:
        return mysql.connector.connect(**read_settings())
    except mysql.connector.Error as error:
        raise SystemExit(f"Cannot connect to MySQL: {error}") from error


def statements(sql):
    """Split a file into single statements, without its comments."""
    return [part.strip() for part in re.sub(r"--.*", "", sql).split(";") if part.strip()]


def create_tables():
    """Create all tables again from sql/schema.sql."""
    connection = connect()
    cursor = connection.cursor()
    cursor.execute("SELECT VERSION()")
    version = cursor.fetchone()[0]
    if int(version.split(".")[0]) < 8:  # older versions read CHECK but ignore it
        raise SystemExit(f"This needs MySQL 8, but the server is {version}")
    for statement in statements((ROOT / "sql" / "schema.sql").read_text("utf-8")):
        cursor.execute(statement)
    connection.close()
    print(f"Tables created in MySQL {version}", flush=True)


def load(table):
    """Send one file to its table. A rejected row stops the run."""
    started = time.time()
    source = read_source(table)
    names = source.column_names
    insert = (f"INSERT INTO {table} ({', '.join(names)}) "
              f"VALUES ({', '.join(['%s'] * len(names))})")
    connection = connect()
    cursor = connection.cursor()
    for batch in source.to_batches(BATCH):
        cursor.executemany(insert, list(zip(*(column.to_pylist() for column in batch.columns))))
        connection.commit()
    connection.close()
    print(f"{table}: {source.num_rows:,} rows in {time.time() - started:.0f}s", flush=True)


def compare(table):
    """Compare rows, empty values and totals of one table with its file."""
    frame = read_source(table).to_pandas()
    expected = {("*", "rows"): len(frame)}
    columns = ["COUNT(*)"]
    for name in frame.columns:
        expected[name, "filled values"] = int(frame[name].notna().sum())
        columns.append(f"COUNT({name})")
        if pd.api.types.is_numeric_dtype(frame[name]):  # also true for True/False columns
            expected[name, "total"] = float(frame[name].sum())
            columns.append(f"SUM({name})")
    connection = connect()
    cursor = connection.cursor()
    cursor.execute(f"SELECT {', '.join(columns)} FROM {table}")
    found = cursor.fetchone()
    connection.close()
    results = []
    for ((name, measure), before), after in zip(expected.items(), found):
        after = float(after or 0)
        allowed = TOLERANCE * max(abs(before), 1)
        if measure == "total":
            allowed += ROUNDED.get(name, 0) * len(frame)
        results.append({"table": table, "column": name, "measure": measure, "file": before,
                        "mysql": after, "matches": abs(before - after) <= allowed})
    return results


def main():
    """Create and fill the tables, then compare each one with its source file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare only, change nothing")
    args = parser.parse_args()
    missing = [table for table in TABLES if not source_file(table).exists()]
    if missing:
        raise SystemExit(f"Missing files: {', '.join(missing)}. Run the clean_*.py scripts first.")
    with ThreadPoolExecutor(3) as pool:
        if not args.check:
            create_tables()
            for group in GROUPS:
                list(pool.map(load, group))
        results = pd.DataFrame([row for rows in pool.map(compare, TABLES) for row in rows])
    folder = OUTPUTS / "database"
    folder.mkdir(parents=True, exist_ok=True)
    results.to_csv(folder / "load_check.csv", index=False)
    wrong = results[~results.matches]
    if len(wrong):
        raise SystemExit(f"FAILED: MySQL differs from the files\n{wrong.to_string()}")
    rows = results.file[results.measure == "rows"].sum()
    print(f"{len(TABLES)} tables, {rows:,.0f} rows: all {len(results)} comparisons match")


if __name__ == "__main__":
    main()
