# Urban Transportation Analytics

How do bus demand, bus speed and crowding interact across New York City, and where could operators act on it?

A Data Wrangling and Visualization course project by **Mohab**, **Youssef** and **Vincent**, going from raw public data through Python cleaning, a MySQL database and Tableau dashboards.

## Status

**Phase 2 (data acquisition and exploration) is ready for review.** All six sources are downloaded and tested. No analytical findings have been produced yet.

| Phase | State |
|---|---|
| 1. Discovery and planning | Approved by Mohab |
| 2. Data acquisition and exploration | In review |
| 3. Python data engineering | Not started |
| 4. SQL database and analysis | Not started |
| 5. Tableau dashboards | Not started |
| 6. Integration and validation | Not started |
| 7. Report and presentation | Not started |
| 8. Final audit | Not started |

## Documents

- [Phase 1 plan](documentation/phase1_plan.md): scope, dataset comparison, questions, database draft, workload and schedule
- [Phase 2 exploration](documentation/phase2_exploration.md): what we downloaded, data problems and decisions
- [Data folder guide](data/README.md): how to download the data yourself
- [Data sources](references/data_sources.md): citations, terms of use and the checks run on each source

## Planned stack

Python 3.12 (Pandas, NumPy, Scikit-learn), MySQL 8.0, Tableau Public.

## How we work

- `main` always holds reviewed work. Each task gets a branch and a pull request, reviewed by one other member.
- Everyone commits from their own GitHub account.
- Raw data, passwords and `.env` files are never committed. Scripts will download the data again.
