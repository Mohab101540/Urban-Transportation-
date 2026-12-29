# 25. Appendices

## 25.1 Project repository

All code, queries, results and dashboards are at https://github.com/Mohab101540/Urban-Transportation-. The large data files are not included, because the scripts can download and build them again.

| Folder | Content |
|---|---|
| `python` | Scripts for collection, cleaning, analysis and checks |
| `sql` | Database schema, 21 queries and 10 export views |
| `tableau` | The workbook with three dashboards, and a picture of each |
| `web_dashboard` | The interactive web version of the results |
| `outputs` | Result tables, charts and the results of the checks |
| `documentation` | Data dictionary, notes on each phase and the steps to build the dashboards |
| `report`, `presentation` | This report, the slides, and questions with answers |
| `tests` | Automatic tests |

The [data dictionary](../documentation/data_dictionary.md) lists every table and column.

## 25.2 How to repeat the project

The project needs Python 3.12, MySQL 8.0 and Tableau Public 2026.3. The Python packages and their versions are in `requirements.txt`. Before the database step, copy `.env.example` to `.env` and enter your own MySQL password. The [database guide](../documentation/phase4_database.md) explains this step.

Run these commands in the project folder, in this order:

```powershell
uv venv --python 3.12 .venv
uv pip install -r requirements.txt

# Collect and clean
.venv\Scripts\python.exe python\download_data.py
.venv\Scripts\python.exe python\clean_bus.py
.venv\Scripts\python.exe python\clean_subway.py
.venv\Scripts\python.exe python\clean_capacity_traffic.py

# Explore and group
.venv\Scripts\python.exe python\explore_data.py
.venv\Scripts\python.exe python\extra_checks.py
.venv\Scripts\python.exe python\eda_bus.py
.venv\Scripts\python.exe python\bus_statistics.py
.venv\Scripts\python.exe python\eda_subway_demand.py
.venv\Scripts\python.exe python\subway_statistics.py
.venv\Scripts\python.exe python\eda_busiest.py
.venv\Scripts\python.exe python\cluster_patterns.py
.venv\Scripts\python.exe python\eda_capacity_traffic.py

# Database and queries
.venv\Scripts\python.exe python\load_database.py
.venv\Scripts\python.exe python\draw_er_diagram.py
.venv\Scripts\python.exe python\run_q1_q3.py --mysql
.venv\Scripts\python.exe python\run_q4_q5.py --mysql
.venv\Scripts\python.exe python\run_q6_q7.py
.venv\Scripts\python.exe python\traffic_and_speed.py

# Dashboards, tests and report
.venv\Scripts\python.exe python\dashboard_findings.py
.venv\Scripts\python.exe python\build_web_dashboard.py
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe python\build_report.py --final
```

The publishers may revise their data. The file `data/raw/manifest.json` holds the query and checksum of every file, so a later download can be compared with ours.

## 25.3 Summary of the checks

| Step | Check | Result |
|---|---|---|
| Collection | Checksums of the raw files | 135 of 135 match |
| Database | Rows, filled values and totals compared with the files | 283 of 283 match |
| Database | Invalid rows that MySQL must reject | 5 of 5 rejected |
| Q1 to Q3 and the export views | MySQL compared with Pandas | 70 of 70 match |
| Q4 and Q5 | MySQL compared with Pandas | 13 of 13 match |
| Q6 and Q7 | MySQL compared with Pandas | 16 of 16 match |
| Tableau dashboards | Main and filtered values compared with SQL and Pandas | All compared values match |
| Code | Automatic tests | 69 of 69 pass |

## 25.4 Web dashboard

We also built a web version of the results. It supports the Tableau workbook, which remains the main dashboard of the project. A reader without Tableau can download the repository and open `web_dashboard/index.html` in a browser. It works without an installation or an internet connection.

![Home page of the web dashboard](../web_dashboard/home.png)

A menu on the left leads to separate pages for demand, routes and stations, bus speed, capacity and daily patterns. Filters for month, mode, route type, borough and day type apply to the whole page. Each chart states which filters it follows, because the datasets do not all have the same detail. A reader can click on a month, borough, route, station or segment for more detail, change most charts to another form or a table, and save the data as CSV or Excel.

The page stores sums and the numbers to divide by, and calculates each average again after a filter. This is the same rule as in Tableau (section 18.2). An automatic test compares its data with the recorded SQL results for Q1, Q4, Q5 and Q7. We also calculated one combination of filters separately in Pandas: Queens, local buses, March to May, weekends. All compared values were the same.

The page has the same limits as the rest of the project. It shows 2023 only, and its notifications list unusual days of that year and gaps in the data.
