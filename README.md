# Urban Transportation Analytics

How do bus demand, bus speed and crowding interact across New York City, and where could operators act on it?

A Data Wrangling and Visualization course project by **Mohab**, **Youssef** and **Vincent**, going from raw public data through Python cleaning, a MySQL database and Tableau dashboards.

## Status

**Phase 3 is in progress.** Bus ridership and speeds are cleaned, and the bus speed queries are written. Capacity, traffic counts and subway data are still to be cleaned by their owners.

| Phase | State |
|---|---|
| 1. Discovery and planning | Approved by Mohab |
| 2. Data acquisition and exploration | Done |
| 3. Python data engineering | Bus part done, other parts to do |
| 4. SQL database and analysis | Not started |
| 5. Tableau dashboards | Not started |
| 6. Integration and validation | Not started |
| 7. Report and presentation | Sections 6, 7, 10 (bus data) and 11 (bus data) drafted |
| 8. Final audit | Not started |

## Documents

- [Phase 1 plan](documentation/phase1_plan.md): scope, dataset comparison, questions, database draft, workload and schedule
- [Phase 2 exploration](documentation/phase2_exploration.md): what we downloaded, data problems and decisions
- [Phase 3 bus cleaning](documentation/phase3_bus_cleaning.md): changes, checks and first findings
- [Phase 4 bus speed queries](documentation/phase4_bus_speed_queries.md): Q4 and Q5 results and limits
- Report drafts: [sources and collection](report/06_data_sources_and_collection.md), [cleaning](report/10_data_cleaning.md), [transformation](report/11_data_transformation.md)
- [Data dictionary](documentation/data_dictionary.md): agreed tables, columns and owners
- [Data folder guide](data/README.md): how to download the data yourself
- [Data sources](references/data_sources.md): citations, terms of use and the checks run on each source

## Planned stack

Python 3.12 (Pandas, NumPy, Scikit-learn), MySQL 8.0, Tableau Public.

## How we work

- Finished a task? Pull `main`, run the tests, then push straight to `main`. Nobody has to approve it.
- Everyone commits from their own GitHub account.
- Raw data, passwords and `.env` files are never committed. Scripts will download the data again.
