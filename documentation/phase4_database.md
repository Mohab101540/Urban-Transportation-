# Phase 4: the MySQL database

Owner: Youssef. Files: `sql/schema.sql`, `python/load_database.py` and `python/draw_er_diagram.py`.

The database holds all 17 tables from the [data dictionary](data_dictionary.md), with the same names and columns. Everyone builds the same copy on their own computer.

## 1. Build it on your computer

You need MySQL 8.0 or 8.4. Older versions accept `CHECK` rules but ignore them, so the loader refuses to run on them.

**Step 1. Start MySQL.** On Windows, open *Services* and start `MySQL80`.

**Step 2. Create the database and a user.** Open MySQL Workbench, connect as `root`, choose your own password and run this once:

```sql
CREATE DATABASE urban_transportation CHARACTER SET utf8mb4;
CREATE USER 'transport'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT ALL PRIVILEGES ON urban_transportation.* TO 'transport'@'localhost';
```

The scripts use this user and not `root`, so a mistake cannot reach your other databases.

**Step 3. Save the password in `.env`.** Copy the example file, then open `.env` and fill in `MYSQL_PASSWORD`. Change `MYSQL_PORT` if your server does not use 3306. Git ignores `.env`, so it is never uploaded.

```powershell
copy .env.example .env
```

**Step 4. Install the new package and create the cleaned files.** Skip the cleaning scripts you have already run.

```powershell
git pull
uv pip install -r requirements.txt
.venv\Scripts\python.exe python\clean_bus.py
.venv\Scripts\python.exe python\clean_subway.py
.venv\Scripts\python.exe python\clean_capacity_traffic.py
```

**Step 5. Load the database.**

```powershell
.venv\Scripts\python.exe python\load_database.py
```

It took 72 seconds on Youssef's computer. The last line must be:

```text
17 tables, 13,246,378 rows: all 283 comparisons match
```

**Running it again deletes and rebuilds the 17 tables.** Views and other tables are not touched. To compare without changing anything, add `--check`.

### If something goes wrong

| Message | What to do |
|---|---|
| `No .env file` | Do step 3 |
| `Can't connect` | MySQL is not running, or the port in `.env` is wrong |
| `Access denied` | The password in `.env` is not the one from step 2 |
| `Missing files` | Run the cleaning scripts in step 4 |
| `FAILED: MySQL differs` | Your files are not the same as ours. Run the cleaning scripts again |

## 2. Did everything arrive?

Yes. The loader compares every table with its source file: the number of rows, the filled values in every column and the total of every number column. **All 283 comparisons match** for 13,246,378 rows. The full list is in [load_check.csv](../outputs/database/load_check.csv).

## 3. Design

![Database diagram](../outputs/database/er_diagram.png)

- **6 reference tables** describe things: dates, routes, stops, segments, stations and counting sites.
- **11 other tables** hold measurements, prepared summaries, the Q8 groups and the links between sites and stops.

| Decision | Why |
|---|---|
| Several measurement tables, not one | Each source has its own level of detail. One table would need empty or repeated values |
| Keys made of several columns, such as `route_id`, `date_key`, `hour` | They describe what one row is, and MySQL then rejects a repeated row |
| `bus_segment_speeds` has no date | The source gives averages for a month and weekday, not for a day |
| `series` is in the key of `traffic_counts` | Four street segments had two recorders at once |
| `bus_clusters` and `station_clusters` hold only the ID and the group | The files from Q8 also repeat names, boroughs and riders, which are already in other tables |
| Signed numbers | In MySQL, `3 - 5` on unsigned columns is an error |
| `DOUBLE` for miles and minutes | They match the Python totals |
| `DECIMAL` for loads and coordinates | Loads are exact. Coordinates are kept to 6 decimals, about 10 cm |

**The main joining trap is still there.** The database allows a join from `bus_ridership` to `bus_segments` by `route_id`, but it counts every rider once for each segment. For demand and speed together, use `bus_route_profile`.

## 4. Rules the database enforces

19 foreign keys make sure that every route, stop, station, site and date exists. `CHECK` rules reject impossible values. `tests/test_database.py` tries to insert five bad rows and expects MySQL to refuse each one:

| Bad row | Rule that stops it |
|---|---|
| The same date twice | Primary key |
| A route that does not exist | Foreign key |
| Hour 24 | `CHECK` |
| A load of 120% | `CHECK` |
| A linked stop 251 m away | `CHECK` |

## 5. Redraw the diagram

The diagram is drawn from the live database, so it always matches the real schema.

```powershell
.venv\Scripts\python.exe python\draw_er_diagram.py
```
