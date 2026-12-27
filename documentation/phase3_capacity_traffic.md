# Phase 3: express capacity and traffic counts

Owner: Youssef. Sources: S3 and S6. Scripts: `python/clean_capacity_traffic.py` and `python/eda_capacity_traffic.py`.

Numbers come from [capacity_traffic_quality.json](../outputs/cleaning/capacity_traffic_quality.json) and [capacity_traffic_results.json](../outputs/cleaning/capacity_traffic_results.json).

## 1. Before and after

| | Rows before | Rows after | Columns before | Columns after |
|---|---|---|---|---|
| Express capacity | 49,336 | 49,336 | 8 | 8 |
| Traffic counts | 85,106 | 85,106 | 14 | 9 |

**No row was removed and no total changed.** The script compares measured trips (290,645), load times trips and vehicles counted (13,366,856) before and after, and stops if they differ. All 16 checks passed.

Two more tables come from the traffic data: `count_sites` (150 sites) and `site_stop_links` (279 links).

## 2. What was changed

| Problem | Rows | Action | Why |
|---|---|---|---|
| Directions written `NB`, `SB`, `EB`, `WB` | All | Written `N`, `S`, `E`, `W` | `bus_segments` uses one letter |
| Load from fewer than 3 measured trips | 18,956 | Flagged | Weak evidence |
| Load of 100% | 12 | Noted. All are in the row above | They rest on 1 or 2 trips |
| Borough in the capacity data | 49,336 | Column dropped | `bus_routes` already holds it |
| Borough is "Other" in `bus_routes` | 7,858 | Noted, not changed | See section 3 |
| Two recorders at one site | 10,143 | Split into two series, flagged | They are not duplicates |
| Extra copies of a recording published at two sites | 2,278 | Noted. All are in the row above | See section 4 |
| Days without all 96 intervals | 2,834 | Flagged | Part of a day would bias the daily pattern |
| Days with no vehicle at all | 1,374 | Flagged | A dead counter or a closed street |
| Counts at 02:00 on 12 March | 16 | Kept and noted | See section 5 |
| Days after a clock change, same recording | 2,112 | Kept, left out of Q9 | See section 5 |
| Locations in feet (EPSG:2263) | 150 sites | Converted to latitude and longitude | Needed for maps and distances |
| Sites without a stop within 250 m | 74 sites | Kept, no link | No timepoint stop is near |

## 3. Express load

Load is the average share of 55 seats that are taken. A load from 1 bus is much weaker evidence than a load from 50, so **every average is weighted by measured trips**.

| Average load | |
|---|---|
| Every row counts the same | 29.2% |
| **Weighted by trips** | **36.3%** |
| Weighted, without the flagged rows | 37.6% |

The flagged rows are 38% of the rows but only 9% of the trips. Weighting already makes their effect small, so we keep them.

**Do not call the 12 rows at 100% full buses.** Each one rests on 1 or 2 trips. Without the flagged rows, the highest load is 99%.

**Six routes have two boroughs.** `SIM1C`, `SIM33C`, `SIM3C`, `SIM4C`, `SIM4X` and `SIM8X` are "Other" in `bus_routes`, which is the label in the published speed data. The capacity data says Staten Island. All other routes agree. A filter for Staten Island would therefore miss these six.

Directions stay separate. Averaging both would hide a full bus in one direction behind an empty one in the other.

## 4. Four segments with two recorders

Segments `50963`, `196368`, `144019` and `144024` have two different volumes for 4,767 times.

### How we told the recorders apart

The file does not say which recorder a row belongs to, and the order changes from day to day. But the file stores each recorder in chunks, and a chunk starts just after the last chunk of the same recorder ended. Following the chunks rebuilds each recorder. The script stops if a chunk could belong to both.

Series 1 is the busier recorder, so the numbering is the same on every computer.

| Site | Rows, series 1 | Rows, series 2 | Average, series 1 | Average, series 2 | Correlation |
|---|---|---|---|---|---|
| `144019-W` | 1,337 | 1,344 | 212.3 | 143.6 | 0.72 |
| `144024-S` | 1,344 | 1,152 | 343.7 | 86.1 | 0.71 |
| `196368-E` | 1,331 | 1,152 | 81.2 | 60.8 | 0.87 |
| `50963-W` | 1,152 | 1,331 | 81.2 | 60.8 | 0.87 |

![Two recorders on 3 Avenue Bridge](../outputs/eda/traffic_paired_series.png)

**This corrects Phase 2.** There, the correlation for `144024` was -0.50, and we thought the recorders might face opposite ways. That test paired rows by their order in the file, which mixed the two recorders. Once separated, they rise and fall together.

### The two Sutter Avenue sites hold the same recordings

Inside one site, the two series never have the same volume. But **between** `50963-W` and `196368-E`, series 1 is identical at all 1,139 shared times, and so is series 2. The same two recordings were published under both segments. This match also supports our method. The two sites were separated independently, and both gave the same two recordings.

One recorder for each direction would explain it, but the source does not say. Never add these two sites together: it would count the same vehicles twice.

**Decision:** keep all 10,143 rows of the four segments with `is_paired_series`, and leave them out of Q9.

## 5. Days and clock changes

| | Site-days | Days per series |
|---|---|---|
| All | 844 | 894 |
| Complete (96 intervals) | 828 | 857 |

The second column is higher because two recorders on one day count as two. We judge each recorder by itself.

- **A dead counter looks complete.** Site `115413-N` has 15 days with zero vehicles, and 14 of them have all 96 intervals. We added `is_all_zero_day`, because `is_complete_day` alone would let them into Q9.
- **02:00 on 12 March did not exist**, but four sites have counts for it. The bus tables drop this hour. Here the vehicles are real, so we keep the 16 rows. The recorders probably did not change their clocks.
- **Their later times may be an hour off**, until the recorder was taken away. The four sites counted on 5 November look the same: they have 96 intervals on a day that lasted 25 hours. We compared the daily pattern before and after, but there are too few days to be sure. We therefore leave 22 days at 8 sites out of Q9, from each clock change to the end of the recording.
- **Unusual days:** no complete day is more than 3 times above or below its site's median day.

**Ready for Q9:** 736 complete days at 135 sites, before asking whether a bus stop is near.

## 6. Locations and bus stops

![Counting sites on the bus stop map](../outputs/eda/traffic_sites_map.png)

The grey dots are bus stops, which use a different source and already have latitude and longitude. All 150 sites land on the city, and the boroughs form the groups we expect.

76 of 150 sites have at least one bus stop within 250 m. The bus data lists only timepoint stops, where buses are timed, so ordinary stops nearby are not counted. A link only means **near**: the stop may be on another street, or serve the other direction. Q9 therefore uses a stricter match of its own, in `python/traffic_and_speed.py`: same street, same direction, and the counter between two stops.

## 7. Limits

- The load is an average over an hour, so one full bus can hide among emptier ones.
- Capacity covers express routes from April to September 2023 only.
- Traffic counts cover 127 segments, usually for 5 days. They say nothing about the whole city or about seasons.
- The rule for joining chunks depends on the order of rows in the published file. The script stops if that order no longer makes sense.

## 8. Run it

Run `clean_bus.py` first, because the links need `bus_stops`.

```powershell
.venv\Scripts\python.exe python\clean_capacity_traffic.py
.venv\Scripts\python.exe python\eda_capacity_traffic.py
.venv\Scripts\python.exe -m pytest
```
