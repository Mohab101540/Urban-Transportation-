# Phase 2: data acquisition and exploration

Data downloaded on 27 December 2026, covering 2023. Numbers come from [results.json](../outputs/exploration/results.json), produced by `python/explore_data.py`. Lines marked "extra check" come from [extra_checks.json](../outputs/exploration/extra_checks.json), produced by `python/extra_checks.py`.

## Result

**All six sources are suitable, and the scope stands.** Every table has a unique key except the traffic counts, where four street segments need a decision. Four assumptions in the Phase 1 plan were wrong and have been corrected (section 4).

## 1. What we have

| Source | Rows | Covers | Unique key |
|---|---|---|---|
| S1 Bus ridership | 3,723,000 | 425 route codes, every hour of 2023 | Route, hour |
| S2 Bus speeds | 5,809,047 | 346 routes, 3,210 stops, 12 months | Route, direction, route type, stop order, both stops, **road distance**, month, day of week, hour |
| S3 Express capacity | 49,336 | 79 routes, 26 weeks from April to September | Route, direction, week, day type, hour |
| S4 Subway ridership | 3,662,892 | 426 station complexes and 2 tram stations | Complex, hour |
| S5 Subway complexes | 445 | Reference table | Complex |
| S6 Traffic counts | 85,106 | 127 street segments, 844 site-days | Site, direction, time, except 4 segments |

After fare types are summed, S1 holds 398,414,042 bus riders and S4 holds 1,147,147,510 subway and tram riders.

**Was summing at the portal safe?** Yes. For 8-14 May we also downloaded every fare type (1,713,600 bus rows and 491,415 subway rows) and summed them ourselves. Every route-hour and station-hour matched exactly.

**Are the files intact?** Yes. All 135 files matched the checksums recorded at download (extra check).

## 2. Joins across the full year

| Join | Result |
|---|---|
| Bus ridership to speeds, codes as published | 342 routes, 98.6% of riders |
| Bus ridership to speeds, after fixing `Q06`-`Q09` | 346 routes, **99.998% of riders** |
| Express capacity to both bus tables | 79 of 79 routes |
| Subway ridership to complexes | 426 of 428, only the 2 tram stations are missing |

- The code fix creates no clashes between routes.
- The one unmatched route with riders is `BX18`: 6,642 riders, all in January (extra check). `BX18A` and `BX18B` exist as separate codes. We will keep `BX18` separate, because we cannot tell how its riders divide between them.
- The 19 complexes without ridership are all on Staten Island.

## 3. Data quality findings

| # | Source | Finding | Decision for Phase 3 |
|---|---|---|---|
| 1 | S1 | 1,465,361 rows (39%) have zero riders. The table has a row for every route and hour, whether or not buses ran | Remove the 78 route codes with no riders all year (683,280 rows) and log them. For other routes, use bus trips in S2 to separate "no service" from "no riders" |
| 2 | S4 | No zero rows. Quiet station-hours are simply missing | Fill gaps of up to 6 hours with zero. Mark longer gaps as "closed or unknown" and leave them out of averages (see below) |
| 3 | S2 | 92,339 rows repeat unless road distance is part of the key. The same two stops appear with slightly different path lengths, such as 1.351 and 1.353 miles | Keep all rows. They are one hour split into parts, not double counts (see below) |
| 4 | S2 | `timestamp` disagrees with `day_of_week` in 86% of rows | Drop `timestamp`. Use month, day of week and hour |
| 5 | S2 | 676,509 rows (12%) rest on fewer than 5 bus trips | Flag and weight by trips |
| 6 | S2 | 2 stops (`992049`, `992055`) never have coordinates, affecting 2,192 rows on Q37 and Q60 | Keep in speed analysis, leave off maps |
| 7 | S2 | Published speed differs from distance divided by time by more than 1% in 1,387 rows (0.02%) | Recalculate speed from distance and time, and flag these rows |
| 8 | S2 | 17,698 rows above 30 mph and 5,996 below 2 mph | Investigate by route type before labelling any as outliers |
| 9 | S3 | 18,956 rows (38%) rest on fewer than 3 measured trips. Average load is 29% unweighted but 36% weighted by trips | Always weight by trips |
| 10 | S3 | All 12 rows at 100% load rest on 1 or 2 trips | Flag as unreliable, not as proof of full buses |
| 11 | S6 | 4,767 repeated times on 4 segments, and **every pair has a different volume** | Do not delete. Keep both series, flag them, and leave them out of Q9 unless explained |
| 12 | S6 | 828 of 844 site-days are complete. The typical segment has 5 days of counts | Use complete days only. Make no seasonal claims |
| 13 | S6 | Segment 41425 has two locations, one for each direction | Identify sites by segment and direction |

### Split rows in the speed table

Some segment-hours are spread over two or three rows. If those rows were copies, weighting by trips would count buses twice, so we tested them (extra check):

| Rows differ only in | Groups | Groups with identical time and trips |
|---|---|---|
| Road distance | 91,992 | 2 |
| Stop order | 62,316 | 24 |

- The values almost always differ, so these are parts of the same hour and adding them is correct.
- **August is unusual:** 60,093 of the stop-order groups are in that month, across 74 routes. That explains its 50,000 extra rows. Its trips per day (235,546) are within the range of the other months (221,888 to 241,461), so buses are not counted twice. A mid-month schedule change would explain it, but we have not confirmed that.
- In Phase 3 we will combine rows by route, direction, route type and stop pair, weighted by trips, and ignore stop order.

### Missing subway hours

85,960 station-hours have no row (extra check).

| Length of gap | Station-hours |
|---|---|
| Up to 6 hours | 44,111 |
| 7 to 23 hours | 26,628 |
| 24 hours or more | 15,221, at 100 stations |

Only half of the missing hours fall between midnight and 5 a.m. Filling every gap with zero would make closed stations look unpopular. The 6-hour limit is our judgement, and Phase 3 will test how much the results depend on it. Gaps of a day or more are listed in [subway_long_gaps.csv](../outputs/exploration/subway_long_gaps.csv).

### What express load means

The publisher defines it as the average percentage of **55 seats** occupied during the hour ([metadata](https://data.ny.gov/api/views/4tpr-3bvc.json)). It is an average across buses, so one full bus can be hidden by emptier ones. The metadata does not say whether values are capped at 100%.

### Clock changes

From the extra checks:

- **12 March, 02:00** did not exist. S4 has no row, and S1 has rows with zero riders. We will drop this hour.
- **5 November, 01:00** happened twice, but each table has one row per route or station. Bus riders were 3,632, against 3,820 at the same hour a week earlier, so the two hours do not appear to be added together. We will keep the row and note it.

## 4. Corrections to the Phase 1 plan

| Phase 1 assumption | What the full data shows |
|---|---|
| Segment, month, day and hour identify a speed row | Road distance is also needed |
| Missing coordinates can be filled from the same stop | Both stops lack coordinates everywhere in the table |
| Repeated traffic counts may be duplicates | Volumes always differ, so they are not copies. The cause is unknown |
| Zeros mean inactive routes or no riders | Many are padding for hours when a route may not run |

## 5. Open question

**Why do four segments have two traffic series?** They are on Sutter Avenue (`50963`, `196368`) and 3 Avenue Bridge (`144019`, `144024`). Two recorders or separate lanes would explain it, but the published data does not say. On `144024` the two series move in opposite ways (correlation -0.50), which could mean opposite traffic directions. This affects only Q9, our lowest-priority question.

## 6. Repeat this work

```powershell
.venv\Scripts\python.exe python\download_data.py
.venv\Scripts\python.exe python\explore_data.py
.venv\Scripts\python.exe python\extra_checks.py
```

Column types, missing values and ranges are in [column_profile.csv](../outputs/exploration/column_profile.csv). Coverage of each bus route is in [route_coverage.csv](../outputs/exploration/route_coverage.csv).
