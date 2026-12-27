# Dashboard 3: demand and capacity

Proposed by Vincent, for Youssef to agree or change. It answers Q6, Q7 and Q8. No chart is built yet.

**The message:** a route can be busy, slow or full, and these are three different problems.

## 1. Layout

Fixed size, 1200 x 900 pixels. Dashboards 1 and 2 will use the same size and header.

```text
+--------------------------------------------------------------------------------+
| DEMAND AND CAPACITY: which routes are busy, slow or full?                      |
| New York City, 2023            Filters: [Borough v]  [Route type v] (Q6 only)  |
+-------------------+-------------------+-------------------+--------------------+
| KPI 1 (Q6)        | KPI 2 (Q7)        | KPI 3 (Q7)        | KPI 4 (Q8)         |
| Busy and slow     | Fullest weekday   | Average express   | Riders at Evening  |
| routes            | hour, with route  | load              | stations           |
+-------------------+-------------------+-------------------+--------------------+
| A. Are busy routes also slow? (Q6)    | B. How full do express buses get? (Q7) |
|                                       |    [Weekday/Weekend v]  [Direction v]  |
|  speed |  .  quick,   |  quick,       |            05 06 07 08 ... 17 18 .. 22 |
|  mph   |  .  quiet  . |  busy  .      |  Route, N  -- ## ## ## ... -- -- .. -- |
|        |--------------+----------     |  Route, S  -- -- -- -- ... ## ## .. -- |
|        | . slow,   .  |  slow,  o     |  (the 15 route directions with the     |
|        |   quiet      |  busy  o  o   |   fullest hour, fullest first)         |
|        +------------------------      |  April to September 2023 only          |
|       riders per day, Mon to Fri      |                                        |
+---------------------------------------+----------------------------------------+
| C. Which daily patterns exist? (Q8)   | D. Where are the station groups? (Q8)  |
|  Bus routes        Stations           |                                        |
|   /\      /\        /\       /\       |        map, one circle per station     |
|  /  \____/  \      /  \_____/  \      |        colour = group                  |
|  05   12   17      05   12   17       |        size = weekday riders           |
+---------------------------------------+----------------------------------------+
| Bus speed is not proof of traffic. Load covers 79 express routes only.         |
+--------------------------------------------------------------------------------+
```

It reads from top left: busy against slow (A), then how full (B), then when and where demand happens (C, D).

## 2. The four charts

| | Type | Shows | Tooltip | Builds |
|---|---|---|---|---|
| A | Scatter, one dot per route | Riders per day, Monday to Friday, against bus speed. Median lines make four quadrants | Route, borough, type, riders, speed, Q8 group | Youssef |
| B | Heatmap | Express load by route direction and hour | Route, direction, hour, load, trips measured | Youssef |
| C | Lines, two panels | Average share of weekday riders by hour in each group | Group, hour, share, number of places | Vincent |
| D | Map | Stations by group | Station, borough, group, weekday riders | Vincent |

**Rules for A**
- Show one route type at a time and start with Local. Express buses use highways, so mixing the types would make them look "quick" for the wrong reason. The median lines are then medians within that type.
- 34 small routes have no Q8 group, so the tooltip should say "not grouped". `BX18` has no speed, so it cannot be shown.
- Call it "bus speed". Boarding passengers also slow buses, so the chart shows an association and not a cause.

**Rules for B**
- Fix the colour scale at 0% to 100%. The fullest weekday hour of any route direction averages 82%, and half of them never pass 47%. An automatic scale would make half-empty buses look full.
- Hide or grey out cells with fewer than 30 measured trips. That is 389 of the 1,604 weekday cells.
- Keep directions apart, and write "April to September 2023" in the title. The other charts cover the whole year.
- Weekends have data for only 29 of the 79 routes, so start with Weekday.

**Filters**
- Borough works on A, B and D. C always shows the whole city, because the groups were made for the whole city.
- Route type works on A only. B holds express routes only. Filters are parameters, as in [dashboard 1](dashboard1_steps.md), and a parameter is shared by the whole workbook. A therefore needs its own one, such as `Route type for chart A`, without "All" and starting at Local. Borough can reuse `Choose borough`.
- Clicking a dot in A should **highlight** the route in B and not filter it. Only 79 routes have load data, so a filter would usually empty the heatmap.

**Colours**, the same as in our report charts: Local `#257de0`, SBS `#f47230`, Express `#00b894`. Groups: Morning `#f47230`, Two-peak `#8a8a8a`, Evening `#257de0`, All-day `#257de0`, Peak-only `#00b894`. Heatmap: one blue, light to dark.

## 3. KPIs

All four describe the whole city and do not change with the filters. Each must equal its SQL result.

| KPI | Definition | Value now |
|---|---|---|
| 1. Busy and slow routes | Routes above the median riders and below the median speed of their own type | Youssef's Q6 query |
| 2. Fullest weekday hour | Highest load of one route direction and hour, all weeks together, at least 30 trips | 82%, to be confirmed by Youssef's Q7 query |
| 3. Average express load | All rows, weighted by trips | 36.3%, from Youssef's cleaning |
| 4. Riders at Evening stations | Share of weekday riders | 45%, from `q8_results.json` |

## 4. Data for Tableau

These views are in `sql/export_views.sql`. Run `python\run_q1_q3.py` to save them as CSV files in `data/processed/tableau/`. All are small.

| View | One row is | Columns | Rows |
|---|---|---|---|
| `v_d3_route_speed` (A) | Route and time period, Monday to Friday | `route_id`, `borough`, `primary_route_type`, `time_period`, `riders_per_day`, `total_miles`, `total_minutes` | 2,082 |
| `v_d3_express_load` (B) | Route, direction, day type, hour | `route_id`, `borough`, `direction`, `day_type`, `hour`, `load_times_trips`, `trips_measured` | 2,466 |
| `v_d3_group_hours` (C) | Kind, group, hour | `kind`, `cluster`, `hour`, `share`, `places` | 120 |
| `v_d3_places` (D, and group in A) | Clustered route or station | `kind`, `place_id`, `name`, `cluster`, `borough`, `weekday_riders_per_day`, `latitude`, `longitude` | 739 |

**Calculated fields in Tableau**

```text
Bus speed (mph) = SUM([total_miles]) / (SUM([total_minutes]) / 60)
Express load    = SUM([load_times_trips]) / SUM([trips_measured])
```

**Two traps**
- `bus_route_profile` has `speed_mph` but not the miles and minutes behind it, so it cannot be combined over hours or months. For A, take `total_miles` and `total_minutes` from `bus_segment_speeds`, add them up by route first, and only then join the riders.
- Speeds are stored by month and day of the week, so they include the 11 holidays, all on Monday to Friday. A therefore uses all Mondays to Fridays (260 days) for riders as well. Call it "Monday to Friday", because our "Weekday" leaves holidays out.

## 5. Working on one Tableau file

A `.twbx` file cannot be merged by Git, so only one of us edits it at a time. Say so in the group before you start.

1. Vincent creates the workbook with the header, filters, C and D, and pushes it.
2. Youssef pulls, adds A and B, checks KPIs 1 to 3 and pushes.
3. Vincent finishes the alignment and takes the screenshots. We write sections 18 and 19 for this dashboard together.

## 6. Questions for Youssef

1. **Groups in the database:** can you load `outputs/eda/q8_bus_clusters.csv` and `q8_station_clusters.csv` as two tables, `bus_clusters` and `station_clusters`? Then every KPI can be checked in SQL.
2. **Six routes with borough "Other"** (`SIM1C`, `SIM33C`, `SIM3C`, `SIM4C`, `SIM4X`, `SIM8X`): I suggest that B uses Staten Island, as the capacity data does, with a note in the tooltip. Do you agree?
3. **Minimum of 30 trips** in B: is this your choice too, or does Q7 need another limit?
4. **"Close to full":** which load should count? Only 5 of 158 route directions reach 70% in their fullest weekday hour, and 1 reaches 80%.
