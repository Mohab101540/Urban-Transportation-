# Data dictionary and table agreement

This file fixes the table names, columns and owners, so each member can work before the others finish. Files are in `data/processed/` as Parquet. They are not in Git: run the scripts to create them.

**Only the owner changes a table.** If you need a change, ask the owner.

| Tables | Owner | Script | State |
|---|---|---|---|
| `calendar`, all `bus_*` tables | Mohab | `python/clean_bus.py` | Ready |
| `express_load`, `traffic_counts`, `count_sites`, `site_stop_links` | Youssef | `python/clean_capacity_traffic.py` | Ready |
| `station_complexes`, `subway_ridership`, `station_hourly_share` | Vincent | `python/clean_subway.py` | Ready |

## Shared definitions

These live in `python/common.py`. Import them, do not copy them.

- **`date_key`**: the date as a whole number, such as `20230508`.
- **`day_number`**: Monday is 1, Sunday is 7.
- **`hour`**: 0 to 23, the hour that is starting.
- **`day_type`**: `Weekday`, `Weekend` or `Holiday` (US federal holidays, on the day they are observed). 1 January 2023 was a Sunday observed on 2 January, so it counts as `Weekend`.
- **`time_period`**: Night 0-4, Early 5-6, AM peak 7-8, Midday 9-13, PM peak 14-18, Evening 19-23. An hour is "peak" if it carries at least 1.5 times an even share of weekday bus riders.

## Ready: Mohab

### `calendar` (365 rows, key `date_key`)
`date`, `date_key`, `month`, `day_of_week`, `day_number`, `is_weekend`, `is_federal_holiday`, `day_type`

### `bus_routes` (347 rows, key `route_id`)
| Column | Meaning |
|---|---|
| `route_id` | Route code, such as `M15+`. `+` means Select Bus Service |
| `primary_route_type` | The type with the most recorded trips: Local, Limited, SBS or Express. `Unknown` for `BX18` |
| `primary_type_share` | Share of the route's trips that are of that type |
| `route_types` | Every type the route runs |
| `borough` | One borough per route. `Unknown` for `BX18` |
| `riders_2023` | Riders in the year |

### `bus_stops` (3,210 rows, key `stop_id`)
`stop_id`, `stop_name`, `latitude`, `longitude`, `has_location`. Two stops have no name or location.

### `bus_segments` (5,165 rows, key `segment_id`)
`segment_id`, `route_id`, `direction` (N, S, E, W), `route_type`, `from_stop_id`, `to_stop_id`, `miles` (trip-weighted average). `route_id` links to `bus_routes`, and both stop columns link to `bus_stops`.

### `bus_segment_speeds` (5,654,531 rows, key `segment_id`, `month`, `day_number`, `hour`)
| Column | Meaning |
|---|---|
| `trips` | Bus trips recorded |
| `total_miles`, `total_minutes` | Distance and time added over all trips. **To combine rows, add these and then divide. Never average `speed_mph`** |
| `speed_mph` | `total_miles / (total_minutes / 60)` |
| `source_rows` | How many published rows were combined |
| `is_low_sample` | Fewer than 5 trips |
| `is_outlier` | More than 3 times above or below the segment's median speed |
| `is_speed_mismatch` | Published speed did not equal distance divided by time |

### `bus_ridership` (3,039,373 rows, key `route_id`, `date_key`, `hour`)
| Column | Meaning |
|---|---|
| `ridership`, `transfers` | Counts for the hour, all fare types |
| `service_status` | `served`, `no_riders` (buses ran, nobody boarded), `no_service_seen` (zero is probably filler) or `riders_without_speed_data` |

### `bus_route_profile` (699,552 rows, key `route_id`, `month`, `day_number`, `hour`)
`days`, `riders`, `riders_per_day`, `speed_mph` (empty if no speed data), `time_period`. **Use this for Q6**: ridership and speed are already safely joined.

### `bus_hourly_share` (347 rows, key `route_id`)
`weekday_riders_per_day`, then `hour_0` to `hour_23`: the share of weekday riders in each hour. Each row adds to 1. **Use this for Q8.**

## Ready: Youssef

| Table | Key | Columns |
|---|---|---|
| `express_load` | `route_id`, `direction`, `week_start_key`, `day_type`, `hour` | `load_percentage` (0 to 1), `trips_measured`, `is_low_sample` (under 3 trips). **Always weight by `trips_measured`** |
| `count_sites` | `site_id` | `segment_id_dot`, `direction`, `street`, `from_street`, `to_street`, `borough`, `latitude`, `longitude` |
| `traffic_counts` | `site_id`, `series`, `date_key`, `hour`, `minute` | `volume`, `is_paired_series`, `is_complete_day` (96 intervals), `is_all_zero_day` (new: a dead counter still looks complete) |
| `site_stop_links` | `site_id`, `stop_id` | `distance_m` (250 or less) |

`direction` is N, S, E or W, as in `bus_segments`. `site_id` is text, such as `41425-N`. `series` is 1, or 2 for the second recorder at a paired site.

**For daily patterns use `is_complete_day AND NOT is_all_zero_day AND NOT is_paired_series`.** Also leave out the days in `uncertain_clock_days` in `outputs/cleaning/capacity_traffic_results.json`. Never add sites `50963-W` and `196368-E` together: they hold the same recordings.

`express_load.day_type` holds the publisher's own values, `Weekday` and `Weekend`. It has no `Holiday`.

## Ready: Vincent

### `station_complexes` (447 rows, key `complex_id`, text)
| Column | Meaning |
|---|---|
| `name` | Station name with its routes, such as `77 St (6)`. Unique |
| `borough` | Full name |
| `latitude`, `longitude` | Never empty |
| `routes` | Such as `4, 5, 6`. `SIR` for the Staten Island Railway, `Tram` for the trams |
| `mode` | `subway` (includes the Staten Island Railway) or `tram` |
| `has_ridership` | False for 19 Staten Island stations |

### `subway_ridership` (3,707,003 rows, key `complex_id`, `date_key`, `hour`)
| Column | Meaning |
|---|---|
| `ridership`, `transfers` | Counts for the hour, all fare types |
| `is_filled` | True if the source had no row and a gap of up to 6 hours was filled with zero |

**41,849 station-hours have no row**, because the station may have been closed. So choose the average with care:

- **One station's typical hour:** average over the rows that exist.
- **Citywide riders per hour or per day (Q1, Q2):** add up the riders, then divide by the number of calendar days of that type. `AVG(ridership)` would give riders per station, not for the city.

### `station_hourly_share` (428 rows, key `complex_id`)
`weekday_riders_per_day`, then `hour_0` to `hour_23`: the share of weekday riders in each hour. Each row adds to 1. Averages use only the hours that have a row.

## Database only: the Q8 groups

Vincent makes the groups with `python/cluster_patterns.py`, and Youssef loads them from `outputs/eda/`.

| Table | Rows | Key | Other column |
|---|---|---|---|
| `bus_clusters` | 313 | `route_id` | `cluster`: `All-day` or `Peak-only` |
| `station_clusters` | 426 | `complex_id` | `cluster`: `Morning`, `Two-peak` or `Evening` |

Small routes and stations have no group, so use `LEFT JOIN` to keep them. Names, boroughs and locations are in `bus_routes` and `station_complexes`, and `weekday_riders_per_day` is in `bus_hourly_share` and `station_hourly_share`.

The [database guide](phase4_database.md) explains how to build the database.
