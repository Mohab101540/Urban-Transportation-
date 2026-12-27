# 12. Python Implementation

## 12.3 Subway data

### 12.3.1 Scripts

| Script | What it does |
|---|---|
| `clean_subway.py` | Cleans the subway data, writes three tables and tests the gap limit |
| `subway_statistics.py` | Produces the figures on outliers, closures and averages |

Both use the shared tools described in section 12.1. `QualityLog` stops the program if a total changes, and `build_calendar` gives the same day types as the bus data.

### 12.3.2 Measuring the length of a gap

Pandas can fill missing values up to a limit, but it would also fill the first six hours of a longer gap. We needed the length of the **whole** gap before deciding. `present` is a table with one row per hour and one True or False column per station.

```python
missing = ~present[station]
run = present[station].cumsum()  # stays the same all through one gap
length = missing.groupby(run).transform("sum")
```

The running count goes up only when a row exists. All hours in one gap therefore share the same number, and grouping by it gives the length of the gap.

| Hour | Row exists | Running count | Gap length |
|---|---|---|---|
| 01:00 | Yes | 1 | - |
| 02:00 | No | 1 | 2 |
| 03:00 | No | 1 | 2 |
| 04:00 | Yes | 2 | - |

### 12.3.3 Testing the limit

The script repeats the calculation with limits of 3, 6 and 12 hours in every run and saves the comparison (section 10.3.2). The result can therefore be checked again if the data is ever revised.

### 12.3.4 Finding unusual hours

Each hour is compared with the median of the same station, weekday and hour:

```python
usual = rows.groupby(["complex_id", "day_number", "hour"]).ridership.transform("median")
judged = usual >= MIN_USUAL
high = judged & (rows.ridership > OUTLIER_RATIO * usual)
low = judged & (rows.ridership < usual / OUTLIER_RATIO)
```

We used the median and not the mean, because a single event with thousands of riders would pull the mean up and hide itself.

### 12.3.5 Testing

Ten automatic tests check the rules on small examples with known answers. This one proves that a closed day does not lower a station's average:

```python
def test_a_closed_day_does_not_lower_the_average():
    open_day, closed_day = [10] * 24, [None] * 23 + [10]
    share = hourly_share(weekday_rows([open_day, closed_day]))
    assert share.weekday_riders_per_day["1"] == pytest.approx(240)
```

Other tests confirm that a 7-hour gap is left completely untouched and that the hour skipped in March is never filled. We also recalculated the main totals and shares separately in SQL, directly from the raw files, and they matched.

### 12.3.6 Repeating the work

```powershell
.venv\Scripts\python.exe python\download_data.py --only S1 S2 S4 S5
.venv\Scripts\python.exe python\clean_bus.py
.venv\Scripts\python.exe python\clean_subway.py
.venv\Scripts\python.exe python\subway_statistics.py
```
