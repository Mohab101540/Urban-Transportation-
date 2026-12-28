# Urban Transportation Analytics

How do bus demand, bus speed and crowding interact across New York City, and where could operators act on it?

A Data Wrangling and Visualization course project by **Mohab**, **Youssef** and **Vincent**, going from raw public data through Python cleaning, a MySQL database and Tableau dashboards.

## Status

**Phase 3 is in progress.** Bus ridership, bus speeds and subway data are cleaned, and the bus speed queries are written. Express capacity and traffic counts are cleaned too.

| Phase | State |
|---|---|
| 1. Discovery and planning | Approved by Mohab |
| 2. Data acquisition and exploration | Done |
| 3. Python data engineering | Cleaning done for all six sources |
| 4. SQL database and analysis | Database ready. Queries for Q1 to Q7 and the export views written |
| 5. Tableau dashboards | Dashboards 1, 2 and 3 built and checked |
| 6. Integration and validation | Not started |
| 7. Report and presentation | Sections 6 to 17 drafted, dashboards and shared sections to do |
| 8. Final audit | Not started |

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
- [Report guide](report/README.md): who writes which section, the template and how to build the Word file
- [Data dictionary](documentation/data_dictionary.md): agreed tables, columns and owners
- [Bus data slides](presentation/1_bus_data_mohab.pptx) and [questions and answers](presentation/qa_1_bus_data_mohab.md)
- [Data folder guide](data/README.md): how to download the data yourself
- [Data sources](references/data_sources.md): citations, terms of use and the checks run on each source

## Planned stack

Python 3.12 (Pandas, NumPy, Scikit-learn), MySQL 8.0, Tableau Public.

## How we work

- Finished a task? Pull `main`, run the tests, then push straight to `main`. Nobody has to approve it.
- Everyone commits from their own GitHub account.
- Raw data, passwords and `.env` files are never committed. Scripts will download the data again.
