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
| `run_q4_q5.py` | Runs the bus speed queries and checks them in Pandas |

The scripts use Python 3.12. Pandas and NumPy process the data, Matplotlib draws the charts, Requests handles the downloads and Pytest runs the tests. Exact versions are listed in `requirements.txt`.

### 12.1.2 Shared definitions

If two scripts defined "peak hour" differently, their results could not be compared. Shared definitions are therefore written once, in `common.py`:

```python
PERIOD_HOURS = {"Night": range(0, 5), "Early": range(5, 7), "AM peak": range(7, 9),
                "Midday": range(9, 14), "PM peak": range(14, 19), "Evening": range(19, 24)}
```

### 12.1.3 A check that stops the program

The most important tool is `QualityLog`. It records each cleaning rule and compares totals before and after. If they differ, the program stops, so a mistake cannot pass unnoticed into the database.

```python
def check(self, description, before, after, tolerance=0.0):
    passed = bool(abs(before - after) <= tolerance * max(abs(before), 1))
    self.checks.append({"check": description, "before": float(before),
                        "after": float(after), "passed": passed})
    if not passed:
        raise SystemExit(f"FAILED: {description}: {before} became {after}")
```

### 12.1.4 Separating kinds of zero

This function labels each hour by combining the two datasets. `bus_seen` is true when the speed data recorded a bus on that route, in that month, day of the week and hour.

```python
def service_status(ridership, bus_seen):
    return np.select(
        [(ridership > 0) & bus_seen, (ridership == 0) & bus_seen, ridership > 0],
        ["served", "no_riders", "riders_without_speed_data"], default="no_service_seen")
```

It works on whole columns at once, so labelling three million rows needs no loop.

### 12.1.5 Working within limited memory

The computer used had about 2 GB of free memory. The speed data is therefore read and combined **one month at a time**, and small number types are used where possible. The full cleaning takes about a minute.

### 12.1.6 Testing

Seven automatic tests check the rules on small examples with known answers. In this one, three trips run at 10 mph and one at 5 mph over the same mile:

```python
def test_split_rows_use_total_distance_over_total_time():
    out = combine_split_speeds(pd.DataFrame([speed_row(1, 6, 3), speed_row(1, 12, 1)]))
    assert len(out) == 1
    assert out.speed_mph[0] == pytest.approx(4 / (30 / 60))  # 8 mph, not the 8.75 average
```

Running the tests also proves that a failed total really does stop the program.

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
