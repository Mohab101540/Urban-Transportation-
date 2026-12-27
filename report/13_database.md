# 13. Database Design

## 13.1 Purpose

The cleaned files are loaded into a MySQL 8.0 database with 17 tables. The database has two jobs. It answers our questions with SQL, and it protects the data: a row that breaks a rule is rejected.

## 13.2 Structure

| Kind | Tables |
|---|---|
| Reference: one row describes one thing | `calendar`, `bus_routes`, `bus_stops`, `bus_segments`, `station_complexes`, `count_sites` |
| Measurements | `bus_ridership`, `bus_segment_speeds`, `subway_ridership`, `express_load`, `traffic_counts` |
| Prepared summaries | `bus_route_profile`, `bus_hourly_share`, `station_hourly_share` |
| Results of the clustering (Q8) | `bus_clusters`, `station_clusters` |
| Link between two tables | `site_stop_links` |

**Why several measurement tables?** Each source has its own level of detail. Bus ridership is recorded by date, while speed is an average for a month and weekday. Putting them in one table would leave many empty cells or repeat values. Shared reference tables let us combine them safely.

**Normalisation.** Each fact is stored once. The name of a stop is only in `bus_stops`, and the borough of a route is only in `bus_routes`. The three summary tables are an exception. They repeat results that could be calculated, because they save time and prevent a common mistake (section 13.5).

## 13.3 Keys

A primary key says what makes a row unique. Most measurement tables use several columns together:

| Table | Primary key |
|---|---|
| `bus_ridership` | Route, date, hour |
| `bus_segment_speeds` | Segment, month, day of the week, hour |
| `express_load` | Route, direction, week, day type, hour |
| `traffic_counts` | Site, series, date, hour, minute |

19 foreign keys connect the tables. A ridership row, for example, needs a route in `bus_routes` and a date in `calendar`.

## 13.4 Data types and rules

- **Whole numbers** for counts, dates and hours.
- **`DECIMAL`** for loads and coordinates, which need a fixed number of decimals.
- **`DOUBLE`** for miles and minutes, which come from calculations.
- **`NOT NULL`** wherever a value must exist. Only six columns may be empty, such as the location of the two unnamed stops.
- **`CHECK`** for impossible values: an hour above 23, a load above 100% or negative riders.

This table shows most of these rules. It is slightly shortened:

```sql
CREATE TABLE express_load (
    route_id VARCHAR(10) NOT NULL,
    direction CHAR(1) NOT NULL,
    week_start_key INT NOT NULL,
    day_type VARCHAR(7) NOT NULL,
    hour TINYINT NOT NULL,
    load_percentage DECIMAL(3, 2) NOT NULL,
    trips_measured SMALLINT NOT NULL,
    PRIMARY KEY (route_id, direction, week_start_key, day_type, hour),
    FOREIGN KEY (route_id) REFERENCES bus_routes (route_id),
    FOREIGN KEY (week_start_key) REFERENCES calendar (date_key),
    CHECK (load_percentage BETWEEN 0 AND 1 AND trips_measured > 0)
);
```

We tested the rules by trying to insert five bad rows: a repeated date, an unknown route, hour 24, a load of 120% and a linked stop 251 metres away. MySQL refused all five.

## 13.5 A join that the design cannot prevent

A route has many segments. Joining daily ridership to segments by route is allowed, but it counts every rider once for each segment. `bus_route_profile` already holds ridership and speed at the same level, so we use it for this comparison.

## 13.6 Loading and checking

`python/load_database.py` creates the tables and fills them, with reference tables first. It then compares each table with its source file: the number of rows, the filled values in every column and the total of every number column.

| Check | Result |
|---|---|
| Tables | 17 |
| Rows | 13,246,378 |
| Comparisons that match | 283 of 283 |

The password is read from a local file that is never uploaded. Each member builds the same database on their own computer with the steps in the [database guide](../documentation/phase4_database.md).
