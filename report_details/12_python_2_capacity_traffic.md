# 12. Python Implementation

## 12.2 Capacity, traffic counts and the database

### 12.2.1 Scripts

| Script | What it does |
|---|---|
| `clean_capacity_traffic.py` | Cleans both datasets and writes four tables |
| `eda_capacity_traffic.py` | Draws the map and chart that check the cleaning |
| `load_database.py` | Builds the MySQL database, loads it and checks every table |
| `draw_er_diagram.py` | Draws the diagram in section 14 from the live database |
| `run_q6_q7.py` | Runs and checks the queries in section 15.2 |
| `traffic_and_speed.py` | Compares traffic with bus speed for question Q9 |

The cleaning script uses the shared `QualityLog` from section 12.1.3, so it also stops if a total changes. The pyproj library converts the locations.

### 12.2.2 Following a recorder through the file

This is the most important function. It receives the times of one site in file order and works out which of two recorders each row came from (section 10.2.4). The code is slightly shortened:

```python
step = times.diff()
chunk = (~((step > pd.Timedelta(0)) & (step <= MAX_STEP))).cumsum()
for number, first, last in bounds.itertuples():
    follows = [i for i, end in enumerate(ends) if pd.Timedelta(0) < first - end <= MAX_STEP]
    if len(follows) > 1:
        raise SystemExit(f"Two recorders could continue at {first}")
```

A new chunk begins wherever time jumps. Each chunk is then attached to the recorder that stopped just before it. If both could fit, the script stops and does not guess.

The recorders are numbered by volume, with the busier one first. The numbers therefore do not depend on which recorder comes first in the file.

### 12.2.3 Distances without a loop

Each of the 150 sites is compared with every bus stop. NumPy calculates all the distances at once:

```python
metres = np.hypot(site_x[:, None] - stop_x, site_y[:, None] - stop_y) * METRES_PER_FOOT
site, stop = np.nonzero(metres <= LINK_METRES)
```

### 12.2.4 Testing

Eleven automatic tests use small examples with known answers. In this one, a counter that never sees a vehicle still has a complete day, which is why it needs its own flag:

```python
complete, all_zero = flag_days(counts)
assert complete.all()  # a dead counter still looks complete, so it needs its own flag
assert all_zero[counts.site_id == "1-N"].all()
```

### 12.2.5 Loading the database

`load_database.py` works in groups. Tables in the first group depend on nothing. Later groups refer to them, so they must wait. Tables inside one group can be loaded at the same time:

```python
for group in GROUPS:
    list(pool.map(load, group))
```

Rows are sent 20,000 at a time, so a table with millions of rows never has to fit into one command. The connector library fills in the values, and the password comes from a local `.env` file that Git ignores.

After loading, the script adds up every number column in MySQL and in the source file. If one total differs, it stops with an error. The results are in section 13.6.

### 12.2.6 Queries for Q6 and Q7, and the analysis for Q9

`run_q6_q7.py` runs the SQL file in the MySQL database, saves the results and compares them with a separate calculation in Pandas. It also draws the chart of express load.

`traffic_and_speed.py` pairs counters with bus segments. The two sources spell streets differently, so `EAST 116 STREET` and `E 116 ST` are first turned into the same text. The position of the counter along the line between two stops then shows whether the bus passes it:

```python
along = -(start * line).sum(axis=1) / length**2  # 0 at the first stop, 1 at the second
keep = (along >= 0) & (along <= 1) & (away <= NEAR_METRES) & (turned < 90)
```

Nine automatic tests check this logic on small examples. One of them makes sure that a segment on another street, in the opposite direction or further along is not accepted.

### 12.2.7 Repeating the work

```powershell
.venv\Scripts\python.exe python\download_data.py
.venv\Scripts\python.exe python\clean_bus.py
.venv\Scripts\python.exe python\clean_capacity_traffic.py
.venv\Scripts\python.exe python\eda_capacity_traffic.py
.venv\Scripts\python.exe python\clean_subway.py
.venv\Scripts\python.exe python\load_database.py
.venv\Scripts\python.exe python\run_q6_q7.py
.venv\Scripts\python.exe python\traffic_and_speed.py
```
