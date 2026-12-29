# 12. Python Implementation

## 12.3 Subway data and clustering

### 12.3.1 Scripts

| Script | What it does |
|---|---|
| `clean_subway.py` | Cleans the subway data, writes three tables and tests the gap limit |
| `subway_statistics.py` | Produces the figures on daily demand, outliers, closures and averages |
| `eda_busiest.py` | Ranks routes and stations and draws the station map (Q3) |
| `cluster_patterns.py` | Groups routes and stations by daily pattern (Q8) |
| `run_q1_q3.py` | Runs and checks the SQL for Q1 to Q3 and writes the files for Tableau (section 15.3) |
| `dashboard_findings.py` | Combines results from the three dashboards (section 19.4) |

They use the shared tools described in section 12.1. `QualityLog` stops the program if a total changes, and `build_calendar` gives the same day types as the bus data.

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

### 12.3.5 Clustering

We used `KMeans` from Scikit-learn. K-means starts from chosen centres, assigns each place to the nearest one, moves the centres to the middle of their group, and repeats until nothing changes.

```python
def fit(shares, k, seed=SEED):
    return KMeans(n_clusters=k, n_init=STARTS, random_state=seed).fit(shares[HOURS].to_numpy())
```

- **`random_state` is fixed at 42**, so every run gives the same clusters.
- **`n_init` is 20.** The result can depend on the starting centres, so K-means tries 20 and keeps the best. Recent versions of Scikit-learn try only one by default.
- **The shares were not scaled again.** All 24 values already have the same unit. Scaling each hour separately would give the few riders at 03:00 as much influence as the many at 08:00.

The silhouette comes from Scikit-learn. For the elbow, we did not rely on judging the curve by eye. The script draws a straight line from the first point to the last and takes the number of clusters furthest below it:

```python
x = np.linspace(0, 1, len(table))
y = (table.inertia - table.inertia.iloc[-1]) / (table.inertia.iloc[0] - table.inertia.iloc[-1])
table["elbow_distance"] = 1 - x - y
```

K-means numbers its clusters in no fixed order, so cluster 0 could be the morning group in one run and the evening group in another. We therefore name them by a rule: clusters are sorted by their share of riders between 05:00 and 09:59.

### 12.3.6 Testing

For cleaning, ranking and clustering, thirteen automatic tests check the rules on small examples with known answers. This one proves that a closed day does not lower a station's average:

```python
def test_a_closed_day_does_not_lower_the_average():
    open_day, closed_day = [10] * 24, [None] * 23 + [10]
    share = hourly_share(weekday_rows([open_day, closed_day]))
    assert share.weekday_riders_per_day["1"] == pytest.approx(240)
```

For the clustering, a test builds twenty places with two known patterns and checks that both methods find two groups and name them correctly. Other tests confirm that a 7-hour gap is left completely untouched and that the hour skipped in March is never filled. We also recalculated the main totals and shares separately in SQL, directly from the raw files, and they matched.

### 12.3.7 Repeating the work

```powershell
.venv\Scripts\python.exe python\download_data.py --only S1 S2 S4 S5
.venv\Scripts\python.exe python\clean_bus.py
.venv\Scripts\python.exe python\clean_subway.py
.venv\Scripts\python.exe python\subway_statistics.py
.venv\Scripts\python.exe python\eda_busiest.py
.venv\Scripts\python.exe python\cluster_patterns.py
```

The two scripts for SQL and the dashboards, `run_q1_q3.py` and `dashboard_findings.py`, run last. The first one also needs the cleaned capacity data (section 12.2), and the second one needs the results of Q4 to Q7 (sections 15.1 and 15.2).
