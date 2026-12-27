# 12. Python Implementation

## 12.1 Shared tools and bus data

### 12.1.1 Scripts

| Script | What it does |
|---|---|
| `download_data.py` | Downloads all six datasets and records a checksum for each file |
| `explore_data.py`, `extra_checks.py` | Examine the raw data before cleaning |
| `common.py` | Holds the definitions and tools that every cleaning script shares |
| `clean_bus.py` | Cleans the bus data and writes eight tables |
| `eda_bus.py`, `bus_statistics.py` | Produce the bus charts and statistics |
| `eda_subway_demand.py` | Compares subway demand with bus demand by hour and month |
| `run_q4_q5.py` | Runs the bus speed queries in DuckDB or MySQL and checks them in Pandas |

The scripts use Python 3.12. Pandas and NumPy process the data, Matplotlib draws the charts, Requests handles the downloads and Pytest runs the tests. The file `requirements.txt` lists the exact versions.

### 12.1.2 Shared definitions

If two scripts defined "peak hour" differently, their results could not be compared. Definitions used by more than one script are written once, in `common.py`. The time periods are an example:

```python
PERIOD_HOURS = {"Night": range(0, 5), "Early": range(5, 7), "AM peak": range(7, 9),
                "Midday": range(9, 14), "PM peak": range(14, 19), "Evening": range(19, 24)}
```

### 12.1.3 Checking totals automatically

The cleaning scripts use a class called `QualityLog` to record their rules and compare totals before and after. The method below stops the program if two totals differ by more than the allowed tolerance, which is zero unless we state otherwise. A cleaning mistake that changes a total is therefore caught before the data reaches the database.

```python
def check(self, description, before, after, tolerance=0.0):
    passed = bool(abs(before - after) <= tolerance * max(abs(before), 1))
    self.checks.append({"check": description, "before": float(before),
                        "after": float(after), "passed": passed})
    if not passed:
        raise SystemExit(f"FAILED: {description}: {before} became {after}")
```

### 12.1.4 Labelling zeros

This function applies the rules from section 10.1.4. The input `bus_seen` is true when the speed data recorded a bus on that route, in that month, day of the week and hour.

```python
def service_status(ridership, bus_seen):
    return np.select(
        [(ridership > 0) & bus_seen, (ridership == 0) & bus_seen, ridership > 0],
        ["served", "no_riders", "riders_without_speed_data"], default="no_service_seen")
```

`np.select` checks the conditions in order and uses the first one that is true. It works on whole columns at once, so labelling three million rows needs no loop.

### 12.1.5 Working within limited memory

The computer we used had about 2 GB of free memory, too little to hold a full year of speed data comfortably. The script reads and combines this data one month at a time and uses small number types where possible. The full cleaning takes about a minute.

### 12.1.6 Testing

Seven tests check the bus cleaning rules on small examples with known answers. In this one, three trips run at 10 mph and one at 5 mph over the same mile:

```python
def test_split_rows_use_total_distance_over_total_time():
    out = combine_split_speeds(pd.DataFrame([speed_row(1, 6, 3), speed_row(1, 12, 1)]))
    assert len(out) == 1
    assert out.speed_mph[0] == pytest.approx(4 / (30 / 60))  # 8 mph, not the 8.75 average
```

Another test gives `QualityLog` two totals that do not match and confirms that the program stops.

### 12.1.7 Repeating the work

These commands rebuild the bus results from the published data:

```powershell
.venv\Scripts\python.exe python\download_data.py --only S1 S2
.venv\Scripts\python.exe python\clean_bus.py
.venv\Scripts\python.exe python\eda_bus.py
.venv\Scripts\python.exe python\bus_statistics.py
```

The comparison with the subway also needs the cleaned subway data:

```powershell
.venv\Scripts\python.exe python\download_data.py --only S4 S5
.venv\Scripts\python.exe python\clean_subway.py
.venv\Scripts\python.exe python\eda_subway_demand.py
```
