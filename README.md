# Urban Transportation Analytics

How do bus demand, bus speed and crowding interact across New York City, and where could operators act on it?

A Data Wrangling and Visualization course project by **Mohab**, **Youssef** and **Vincent**, going from raw public data through Python cleaning, a MySQL database and Tableau dashboards.

## Results

![Dashboard 2, congestion](tableau/dashboard2.png)

- Bus demand is highest at 07:00 on weekdays, but local buses are slowest at 15:00.
- At peak times, buses are about 25% slower than late in the evening. This adds up to 1.09 million bus-hours in 2023.
- 102 of 346 bus routes are both busy and slow for their type.
- Only 5 of 158 express route directions reach 70% of their seats, even in their fullest hour.

The data covers 2023 only and does not prove why buses are slow. Section 10 of the report lists the limits.

## Start here

| To see | Open |
|---|---|
| The dashboards | [Tableau workbook](tableau/transportation_dashboard.twbx), or download the repository and double-click `web_dashboard/index.html` ([guide](web_dashboard/README.md)) |
| The report | [Report](report/report.md). Run `python/build_report.py` for the Word file. Longer notes on every step are in [report_details](report_details/README.md) |
| The slides | [Presentation](presentation/presentation.pptx) and [questions and answers](presentation/qa_0_general.md) |
| The database | [Schema](sql/schema.sql), [diagram](outputs/database/er_diagram.png) and [how to build it](documentation/phase4_database.md) |
| How to repeat everything | [List of commands](report_details/25_appendices.md) |
## Documents

- [Phase 1 plan](documentation/phase1_plan.md): scope, dataset comparison, questions, database draft, workload and schedule
- [Phase 2 exploration](documentation/phase2_exploration.md): what we downloaded, data problems and decisions
- [Phase 3 bus cleaning](documentation/phase3_bus_cleaning.md): changes, checks and first findings
- [Phase 3 subway cleaning](documentation/phase3_subway_cleaning.md): changes, checks and the test of the gap limit
- [Phase 3 capacity and traffic cleaning](documentation/phase3_capacity_traffic.md): changes, checks and the four segments with two recorders
- [Phase 4 database](documentation/phase4_database.md): how to build it on your computer, the design and the checks
- [Busy routes and express load queries](sql/q6_q7.sql): Q6 and Q7, run with `python/run_q6_q7.py`. Q9 is in `python/traffic_and_speed.py`
- [Phase 4 bus speed queries](documentation/phase4_bus_speed_queries.md): Q4 and Q5 results and limits
- [Demand queries](sql/q1_q3.sql) and [export views](sql/export_views.sql): Q1 to Q3 and the data for Tableau, run with `python/run_q1_q3.py`
- [Dashboard 1](tableau/dashboard1.png) and its [steps](documentation/dashboard1_steps.md): picture, formulas and click-by-click Tableau steps. The workbook is `tableau/transportation_dashboard.twbx`
- [Dashboard 2](tableau/dashboard2.png) and its [steps](documentation/dashboard2_steps.md): the same for Q4, Q5 and Q9
- [Dashboard 3](tableau/dashboard3.png) and its [steps](documentation/dashboard3_steps.md): the same for Q6, Q7 and Q8, and who built which chart
- [Detailed notes](report_details/README.md): the long version of each part, and who wrote what
- [Data dictionary](documentation/data_dictionary.md): agreed tables, columns and owners
- Slides and questions for each speaker: bus data ([slides](presentation/1_bus_data_mohab.pptx), [questions](presentation/qa_1_bus_data_mohab.md)), database and load ([slides](presentation/2_database_load_youssef.pptx), [questions](presentation/qa_2_database_load_youssef.md)), subway and dashboards ([slides](presentation/3_subway_dashboards_vincent.pptx), [questions](presentation/qa_3_subway_dashboards_vincent.md))
- [Data folder guide](data/README.md): how to download the data yourself
- [Data sources](references/data_sources.md): citations, terms of use and the checks run on each source

## Tools

Python 3.12 (Pandas, NumPy, Scikit-learn), MySQL 8.0, Tableau Public 2026.3. The web dashboard uses Apache ECharts 5.6.0.

## How we work

- Finished a task? Pull `main`, run the tests, then push straight to `main`. Nobody has to approve it.
- Everyone commits from their own GitHub account.
- Raw data, passwords and `.env` files are never committed. The scripts download the data again.
