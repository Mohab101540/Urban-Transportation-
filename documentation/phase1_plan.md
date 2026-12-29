# Phase 1 plan

Status: **approved by Mohab**, 27 December 2026, and corrected after [Phase 2](phase2_exploration.md). Evidence for every number here is in [data_sources.md](../references/data_sources.md).

## 1. What we found at the start

- The GitHub repository was empty and the workspace held no datasets, scripts or earlier work.
- Mohab's computer has Python 3.12, MySQL Server 8.0 (switched off), MySQL Workbench and Tableau Public 2026.3.
- That computer has about 16 GB of memory, with about 2 GB free when checked. The pipeline must work month by month, not load a full year at once.

## 2. Recommendation

Study **New York City in 2023**, centred on buses:

> Where and when does New York's bus network carry the most people, where is it slowest, and which express routes run close to full?

Buses are the centre because the MTA publishes their ridership, speed and (for express routes) crowding, and all three share a **route ID and hour of day**. That gives us real joins.

**Why 2023 and not a newer year?** It is the only year in which all of these overlap. The express bus crowding data exists only for April to September 2023. The cost is that our findings describe 2023, before New York's congestion toll data begins in 2025.

### Role of each source

| Source | Role | What it lets us answer |
|---|---|---|
| S1 Bus hourly ridership | Core | Demand by route, hour, weekday and season |
| S2 Bus segment speeds | Core | Where and when buses are slowest |
| S3 Express bus capacity | Core, limited scope | How full express buses get |
| S4 Subway hourly ridership | Second strand | Station demand and its geography |
| S5 Subway complexes | Reference | Station names, boroughs and coordinates |
| S6 Traffic counts | Supporting | Vehicle volumes at sampled streets |

## 3. Dataset comparison

| Criterion | **NYC MTA + NYC DOT** (chosen) | Chicago CTA + Traffic Tracker | London TfL | NYC taxi trips (TLC) |
|---|---|---|---|---|
| Availability | Open API, tested | Open API, tested | Open data site, not tested | Monthly Parquet files, not tested |
| Data quality | Good, with real defects to fix | Not tested in depth | Not tested | Publisher does not guarantee accuracy |
| Records | Millions per year | 1.3M rail, 1.1M bus, 10.8M traffic | Not checked | Not checked |
| Useful columns | 6 to 24 per table | 4 to 5 for ridership, about 20 for traffic | Not checked | Trip times, zones, fares |
| Time coverage | Hourly, 2020 onward | **Daily only** for ridership, 2001 onward | Typical-day figures, per forum posts | Per trip |
| Geography | Stops, stations, segments | Stations; traffic by region | Stations | Taxi zones |
| Relevance | Demand, speed and crowding | Demand and traffic | Demand and crowding | Taxis, not public transport |
| Joins with others | Shared route ID and hour, tested | Shared date only | Not checked | By zone, indirect |
| SQL suitability | Strong: several related tables | Moderate | Moderate | Moderate: one large table |
| Tableau suitability | Strong: coordinates included | Good | Good | Good |

Chicago was the strongest alternative. We rejected it because daily ridership cannot answer the assignment's peak-hour questions.

TfL and TLC were judged from search results only, so treat those columns as provisional.

## 4. Analytical questions

| # | Planning question | Data | Method | Main output |
|---|---|---|---|---|
| Q1 | When does demand peak, by hour and weekday? | S1, S4 | Average riders per hour for each day type | Hour by weekday heatmap |
| Q2 | How does demand change through the year? | S1, S4 | Average daily riders by month | Monthly trend |
| Q3 | Which routes and stations carry the most people? | S1, S4, S5 | SQL ranking with window functions | Ranked list and station map |
| Q4 | Where and when are buses slowest? | S2 | Trip-weighted speed by segment and hour | Segment map |
| Q5 | How much speed is lost at peak times? | S2 | Peak speed compared with the same segment's late-evening speed | Ranking of worst segments |
| Q6 | Are busy routes also slow routes? | S1 + S2 | Join on route, month, weekday and hour, then rank correlation within primary route type (section 5) | Scatter plot with quadrants |
| Q7 | Which express routes run close to full, and which have spare room? | S3 + S1 | Load percentage weighted by trips measured | Route by hour heatmap |
| Q8 | What kinds of daily demand pattern exist? | S1, S4 | K-means on each route's or station's share of riders by hour | Named clusters on a map |
| Q9 | At sampled streets, do vehicle counts and bus speeds move together through the day? | S6 + S2 | Match counting sites to stops within 250 m, compare hourly shapes | Small set of site profiles |

Q8 is our only planned use of Scikit-learn clustering. It answers a real question (commuter, all-day and school patterns need different service) and we will report how the number of clusters was chosen.

### What we will not claim

- **Capacity for ordinary buses or the subway.** Only express routes have load data. For other buses we may show riders per bus trip as a labelled proxy, not as capacity.
- **That traffic congestion is measured directly.** Bus speed is a proxy. Passengers boarding also slow buses, so Q6 shows association, not cause.
- **Citywide traffic volumes.** The counts cover 127 street segments, mostly from March to June and in October.

## 5. The main joining trap

The speed table is not a daily log. Each row is an average for one **segment, month, day of week and hour**. Its `timestamp` column is misleading: a row stamped 1 March 2023 at 09:00 (a Wednesday) is labelled "Friday".

Joining daily ridership straight to segments would count the same riders many times. So we will:

1. Average ridership to route, month, day of week and hour.
2. Roll speeds up to the same level, as total distance divided by total time, weighted by bus trips. A plain average of speeds would be wrong.
3. Only then join, and check that total ridership is unchanged.

Capacity has a third level: week, weekday or weekend, direction and hour. Ridership has no direction. Q7 therefore reports load **by direction**, because averaging both ways would hide a full peak direction. We combine directions only when comparing with ridership.

**Bus ridership has no borough or route type.** Both must come from the speed table:

- **Borough:** each of the 341 routes had exactly one borough value in May 2023. Phase 2 confirmed this for all 346 routes over the full year.
- **Route type:** 114 of those 341 routes run more than one type, such as Local and Limited. Ridership covers all types combined. For Q6 we will combine speeds across types and label each route with a primary type, the one with the most bus trips.

## 6. Known data problems

This is the starting list from Phase 1 samples, for the 40% data-processing criterion. The full-year list and final decisions are in [phase2_exploration.md](phase2_exploration.md).

| Problem | Evidence | Planned handling |
|---|---|---|
| Route IDs differ between tables | `Q06`-`Q09` in ridership, `Q6`-`Q9` in speeds | Standardise, log each change |
| Many zero-ridership rows | 27,702 of 71,400 route-hours in the test week | Separate inactive routes from true zeros. Keep a flag, do not delete silently |
| Speeds based on few trips | 51,223 of 479,057 rows in May have under 5 trips | Flag and weight by trips |
| Loads based on few trips | 18,956 of 49,336 rows have under 3 measured trips | Flag and weight by trips |
| Missing stop coordinates | 98 rows in May (87 for the next stop) | Cannot be filled (Phase 2). Keep in the analysis, leave off maps |
| Candidate duplicate traffic counts | 4,767 repeated site, direction and time keys | Volumes always differ (Phase 2), so keep both and flag them |
| Numbers stored as text | All API values arrive as text | Explicit types, with failures counted |
| Different map systems | Traffic sites appear to use New York State Plane feet (EPSG:2263) | Convert to latitude and longitude, then spot-check |
| Clock-change hours | Station complex 611 is one hour short in March, route M15 is not | Document and handle both clock-change days |
| Load may be capped | The highest load is exactly 100%, on 12 rows | Check the publisher's definition. Crowding beyond full may be invisible |
| Tram stations unmatched | `TRAM1`, `TRAM2` missing from the complexes table | Add as reference rows or report separately |

Outliers: May 2023 speeds range from 0.24 to 39.99 mph, so nothing is obviously impossible. We will investigate extremes by segment and flag them. We will not trim them by formula alone.

## 7. Workflow

```mermaid
flowchart LR
    A[NY State and NYC open data APIs] --> B[Raw files, unchanged]
    B --> C[Python: check, clean, reshape]
    C --> D[Processed files and quality report]
    D --> E[(MySQL 8.0)]
    E --> F[SQL views and analysis queries]
    F --> G[CSV exports]
    G --> H[Tableau Public workbook]
    C -. totals must match .-> F
    F -. KPIs must match .-> H
```

**Download.** Full-detail bus ridership is about 1.7 million rows a week. We will ask the API to sum over fare types to route and hour, and save both the exact query and the untouched response. One test week returned in 9 seconds. We will also keep **one full-detail week** to prove the summing is correct.

**Normalisation.** For Q8, each hour becomes a share of that route's or station's daily riders, so clusters reflect the pattern and not the size.

**Encoding.** Day type, peak period and route type become ordered or one-hot codes only where an analysis needs them. The database keeps readable labels.

**MySQL.** The existing MySQL service is disabled and stores data on drive C. In Phase 4 we propose a separate instance with its data on drive D, leaving the existing service alone.

**Tableau.** Tableau Public's published source list covers files, Google Drive and OData, and does not include database servers. So MySQL views will be exported to CSV and packaged into a `.twbx`. Limit: 15 million rows per workbook, which our summarised exports will stay well under.

## 8. Draft database

The keys were tested in Phase 2. The segment key is route, direction, route type, stop order, both stops and road distance, and four traffic segments need a series number.

```mermaid
erDiagram
    dim_date ||--o{ fact_bus_ridership : "date_key"
    dim_route ||--o{ fact_bus_ridership : "route_id"
    dim_route ||--o{ dim_route_segment : "route_id"
    dim_bus_stop ||--o{ dim_route_segment : "from and to stop"
    dim_route_segment ||--o{ fact_segment_speed : "segment_key"
    dim_route ||--o{ fact_express_load : "route_id"
    dim_date ||--o{ fact_subway_ridership : "date_key"
    dim_station_complex ||--o{ fact_subway_ridership : "complex_id"
    dim_date ||--o{ fact_traffic_count : "date_key"
    dim_count_site ||--o{ fact_traffic_count : "site_key"
    dim_count_site ||--o{ bridge_site_stop : "site_key"
    dim_bus_stop ||--o{ bridge_site_stop : "stop_id"
```

| Fact table | One row is | Expected rows |
|---|---|---|
| `fact_bus_ridership` | Route, date, hour | About 3.0M after removing 78 unused route codes |
| `fact_subway_ridership` | Station complex, date, hour | 3,662,892 |
| `fact_segment_speed` | Segment (including road distance), month, day of week, hour | 5,809,047 |
| `fact_express_load` | Route, direction, week, day type, hour | 49,336 |
| `fact_traffic_count` | Site, direction, date, 15 minutes | Up to 85,106 |

Route type is part of the segment key in `dim_route_segment`, so Local and Limited rows on the same street stay separate. `dim_route` holds only the derived primary type.

Why several fact tables? Each source measures at a different level of detail. Forcing them into one table would create duplicates or blanks. Shared dimensions let us combine them safely.

**Planned SQL:** inner and left joins, `GROUP BY` with `HAVING`, `CASE` for peak periods, CTEs for the join in section 5, and window functions for rankings and peak-hour share.

## 9. Dashboards

| Dashboard | Story | Questions |
|---|---|---|
| 1. Mobility overview | When and where New York travels | Q1, Q2, Q3 |
| 2. Congestion | Where buses lose time | Q4, Q5, Q9 |
| 3. Demand and capacity | Busy, slow and full routes | Q6, Q7, Q8 |

Shared filters: borough, primary route type, day type and hour. Route type applies to bus charts only. Every KPI will be checked against its SQL query.

## 10. Workload

Lead roles stay as assigned. As first written, though, Mohab alone would hold most of the 40% data-processing work, so **cleaning is split by source**. Each member then cleans, models, queries and presents something real.

| | Mohab | Youssef | Vincent |
|---|---|---|---|
| **Lead role** | Data engineering | SQL database | Tableau |
| **Sources to clean** | S1 bus ridership, S2 speeds | S3 capacity, S6 traffic counts | S4 subway, S5 complexes |
| **Python** | Shared download and checking tools, EDA for Q1-Q2 | MySQL loader, EDA for Q7 and Q9 | Clustering for Q8, EDA for Q3 |
| **SQL** | Queries for Q4-Q5 | Schema, constraints, queries for Q6-Q7 | Queries for Q1-Q3, export views |
| **Tableau** | Checks dashboard 2 | Builds dashboard 3 with Vincent | Dashboards 1 and 2, overall design |
| **Report** | Sources and collection, plus everything about the bus data and Q4-Q5 | Database and ER diagram, plus everything about capacity, traffic counts and Q6-Q7 | Dashboards and visual results, plus everything about the subway data and Q1-Q3 |

The full split of all 25 report sections is in the [guide to the detailed notes](../report_details/README.md). All three share the introduction, insights, recommendations, limitations and rehearsal. We will compare workload at the end of each milestone and move tasks if it is uneven.

**Git rule:** everyone commits their own work from their own account. Nobody commits on another member's behalf.

## 11. Schedule

We do not have the submission date, so this is a suggested six-week plan. Send the deadline and we will fit it.

| Week | Milestone | Done when |
|---|---|---|
| 1 | Data downloaded and explored | Six sources saved, keys tested, scope confirmed |
| 2 | Cleaning complete | Each source has a before and after quality table |
| 3 | Database loaded | Keys enforced and totals match Python |
| 4 | Analysis complete | Q1-Q9 answered or dropped with a reason |
| 5 | Dashboards complete | Three dashboards match SQL |
| 6 | Report, slides, rehearsal, audit | Every requirement checked with evidence |

## 12. Risks

| Risk | Response |
|---|---|
| Portal slow or timing out (seen in testing) | Download month by month, retry, keep local copies |
| Keys not unique | Tested in Phase 2 and resolved, except four traffic segments |
| Low computer memory | Process monthly chunks |
| Too much scope | Drop Q9 first, then Q8. Q1 to Q7 are the core |
| Data only on Mohab's computer | Scripts let each member download it again |
| Published Tableau work is public | Acceptable here: all sources are open data with no personal records |

## 13. Decisions for the team

1. Approve New York City 2023 as the scope.
2. Approve splitting the cleaning by source.
3. Provide the submission date.
4. Confirm the course accepts Tableau Public with exported data rather than a live MySQL connection.
