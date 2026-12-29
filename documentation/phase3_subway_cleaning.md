# Phase 3: subway ridership and stations

Owner: Vincent. Sources: S4 and S5. Script: `python/clean_subway.py`.

Numbers come from [subway_quality.json](../outputs/cleaning/subway_quality.json) and [subway_gap_limits.csv](../outputs/cleaning/subway_gap_limits.csv), unless another source is named.

## 1. Before and after

| | Rows before | Rows after | Columns before | Columns after |
|---|---|---|---|---|
| Subway ridership | 3,662,892 | 3,707,003 | 5 | 6 |
| Station complexes | 445 | 447 | 16 | 8 |

**No riders were lost or added.** The total is 1,147,147,510 before and after, and the script stops if it differs. It includes the two tram stations and two Staten Island Railway stations. All 13 checks passed.

A third table, `station_hourly_share`, has one row for each of the 428 stations with ridership.

## 2. What was changed

| Problem | Rows | Action | Why |
|---|---|---|---|
| Negative transfers | 3 | Set to zero | A count of people cannot be negative |
| Gaps of up to 6 hours | 44,111 | Filled with zero, `is_filled` | The source leaves out hours with no riders |
| Gaps of more than 6 hours | 41,849 | Left missing | The station may have been closed |
| `TRAM1`, `TRAM2` missing from the stations file | 2 | Added, `mode` = tram | Otherwise their riders would be lost in a join |
| Borough codes `M`, `Bx`, `Bk`, `Q`, `SI` | 445 | Written in full | Matches the bus tables |
| Staten Island Railway stations | 21 | `mode` = subway | Agreed modes are subway and tram. `routes` says `SIR` |
| Columns the project does not use | - | Dropped | `transit_mode` is replaced by `mode`. Others, such as accessibility notes, are not needed |
| Stations without ridership | 19 | Kept, `has_ridership` = false | All are on Staten Island. The station list stays complete |

### Negative transfers

All three rows are at Beach 67 St (station `204`) on 21 December, at 10:00, 11:00 and 12:00, with -1, -1 and -9 transfers.

We asked the portal for the same hours split by fare type. Each negative value sits in one category, "OMNY - Full Fare", and every other category shows zero transfers. The portal has no other negative transfer rows in 2023. It may be a correction entry, but the source does not explain it.

We set the three values to zero. Total transfers rise by 11, from 49,756,862 to 49,756,873. The riders in these rows were not changed.

The two portal queries, on dataset `wujg-7c2s`:

```sql
SELECT transit_timestamp, payment_method, fare_class_category, ridership, transfers
WHERE station_complex_id = '204' AND transit_timestamp >= '2023-12-21T10:00:00'
  AND transit_timestamp <= '2023-12-21T12:00:00'

SELECT station_complex_id, date_trunc_ymd(transit_timestamp) AS day, count(*), sum(transfers)
WHERE transfers < 0 AND transit_timestamp >= '2023-01-01T00:00:00'
  AND transit_timestamp < '2024-01-01T00:00:00'
GROUP BY station_complex_id, day
```

### Missing hours

The source has no zero rows, so an hour without riders is simply absent. 85,960 station-hours are missing.

- **Up to 6 hours:** we add a row with zero riders and mark it `is_filled`.
- **Longer:** we add nothing. A zero would say "nobody came" when the station may have been closed.
- A gap is filled completely or not at all. The first six hours of a longer gap are not filled.

02:00 on 12 March did not exist, because clocks moved forward. It is not filled and does not count towards the length of a gap. 01:00 on 5 November happened twice but has at most one row per station, which we kept as published.

### Stations

- `name` is the source's display name, such as `77 St (6)`. The shorter stop name is not unique.
- Tram names and coordinates come from the full-detail week, 8 to 14 May.
- The agreed values of `mode` are subway and tram, so Staten Island Railway stations are `subway`. Their `routes` value is `SIR`.
- Station IDs stay as text, because `TRAM1` is not a number.

### Outliers

`python/subway_statistics.py` compares each hour with the same station's median for that weekday and hour. It finds 2,133 hours more than 3 times above it and 23,069 below a third of it, where at least 100 riders are usual. We kept them all: the largest are at 161 St-Yankee Stadium, and 47% of the low ones fall on federal holidays. Details are in [subway_statistics.json](../outputs/eda/subway_statistics.json) and [section 10.3.6 of the detailed notes](../report_details/10_cleaning_3_subway.md).

## 3. Does the 6-hour limit matter?

The limit is our judgement, so we repeated the calculation with 3 and 12 hours.

| | 3 hours | **6 hours** | 12 hours |
|---|---|---|---|
| Station-hours filled | 31,882 | **44,111** | 57,290 |
| Sum of station weekday averages | 3,625,633 | **3,625,168** | 3,624,828 |
| The same, 00:00 to 04:59 only | 56,596 | **56,398** | 56,323 |
| Largest change in one station's average | +0.91% | - | -1.79% |
| Largest change in one hour's share, percentage points | 0.27 | - | 0.38 |
| Stations replaced in the top 20 | 0 | - | 0 |

Weekdays leave out federal holidays. The sum of station averages is **not** the number of riders carried on an average weekday, because closed hours are left out of each station's average. Use it only to compare limits.

**The results barely depend on the limit.** The sum moves by about 0.01%, the night average by less than 0.4%, and the 20 busiest stations stay the same.

**Weakness of the rule.** 4,184 of the filled hours (9%) usually have at least 100 riders at that station, weekday and hour. These may be short closures and not quiet hours. As a rough upper estimate, the filled hours would usually hold about 1.5 million riders, or 0.13% of the year, so the effect on totals is small. Anyone studying single stations or nights can leave these rows out with `is_filled`.

## 4. Transformations

- **Normalisation:** `station_hourly_share` turns each station's hours into shares of its weekday riders, so big and small stations can be compared by pattern.
- **How the average works:** for each station and hour, we average over the weekdays that have a row, then add the 24 averages. Dividing by every weekday would count a closed station as an empty one.
- **Difference from the bus table:** `bus_hourly_share` divides by every weekday, because the bus table already has a row for each hour. The meaning is the same.

## 5. Limits

- We infer closures from missing rows. The data does not say when a station was closed.
- Riders are counted where they enter. The data does not show where they leave or how full trains are.
- Only 2 of the 21 Staten Island Railway stations have ridership, so Staten Island is not comparable with the other boroughs.

## 6. Run it

```powershell
.venv\Scripts\python.exe python\clean_subway.py
.venv\Scripts\python.exe python\subway_statistics.py
.venv\Scripts\python.exe -m pytest
```

It takes under a minute. Running it twice gives identical files.
