# 15. SQL Queries and Analysis

## 15.3 Demand queries (Q1, Q2 and Q3) and export views

Q1 asks when demand peaks, Q2 how it changes through the year, and Q3 which routes and stations carry the most people. Eight queries in `sql/q1_q3.sql` answer them. Ten views in `sql/export_views.sql` prepare the data for Tableau. Section 16 describes the patterns themselves, so this section explains how the queries work.

### 15.3.1 Rules used in every query

The ridership tables have one row per route or station and hour. An average taken directly on these rows would give riders per route or per station, and not for the city. The queries for Q1 and Q2 therefore add up the whole city for each date first, and only then take the average over the dates.

Federal holidays have their own day type and are not counted as weekdays. The two tram stations are left out of Q1 and Q2, which describe the subway, but stay in the ranking of stations in Q3.

The ranking in Q3 uses the riders of the whole year. The weekday and weekend averages shown next to it divide by the number of calendar days, 249 weekdays and 105 weekend days. Dividing only by the days that have data would raise the average of a station because it had been closed.

### 15.3.2 The queries

| Query | Question | Main SQL techniques |
|---|---|---|
| `q1_1` | How many people travel in each hour of the week? | CTE, `UNION ALL`, `AVG` over daily totals |
| `q1_2` | Which weekday hours are peak hours? | Window `SUM`, `RANK`, `CASE` |
| `q1_3` | How do weekends and holidays compare with weekdays? | `FIRST_VALUE` |
| `q2_1` | How does demand change from month to month? | Conditional `AVG`, `LAG`, window `AVG` |
| `q3_1` | Which bus routes are busiest? | `RANK`, running `SUM`, subqueries |
| `q3_2` | Which stations are busiest? | `RANK`, running `SUM`, subqueries |
| `q3_3` | Do a few places carry most of the demand? | Running `SUM` with `PARTITION BY` |
| `q3_4` | Which borough carries the most, and what is its busiest place? | `ROW_NUMBER` with `PARTITION BY` |

### 15.3.3 Example: how many places carry half of the riders?

Query `q3_3` needs a running total, which an ordinary `GROUP BY` cannot calculate. It is shortened here to stations only.

```sql
WITH totals AS (
    SELECT complex_id, SUM(ridership) AS riders
    FROM subway_ridership
    GROUP BY complex_id
),
running AS (
    SELECT riders,
           SUM(riders) OVER () AS all_riders,
           SUM(riders) OVER (ORDER BY riders DESC, complex_id
                             ROWS UNBOUNDED PRECEDING) AS riders_so_far
    FROM totals
)
SELECT COUNT(*) AS places,
       SUM(CASE WHEN 2 * (riders_so_far - riders) < all_riders
                THEN 1 ELSE 0 END) AS places_for_half
FROM running;
```

The first step adds up the year for each station. The second goes down the list from the busiest station and adds each one to those before it. The last step counts a station if the busier ones together have not yet reached half of all riders. The result is 63 of 428 stations. The full query gives the same number for buses, 63 of 347 routes.

### 15.3.4 Demand compared with weekdays

| Day type | Days | Bus riders per day | Subway riders per day |
|---|---|---|---|
| Weekday | 249 | 1,277,606 | 3,616,778 |
| Weekend | 105 | 685,842 (54%) | 2,093,198 (58%) |
| Federal holiday | 11 | 752,431 (59%) | 2,167,307 (60%) |

The percentages compare each value with the weekday average. For both modes, a federal holiday is closer to a weekend day than to a weekday, which supports our decision to keep holidays apart.

Query `q2_1` compares each month with the one before. The largest change on weekdays is in September, when both modes recover from their summer low: buses rise by 8.5% and the subway by 11.2%.

### 15.3.5 Views for Tableau

Tableau Public cannot connect to MySQL, so each view is saved as a CSV file. The tables have up to 5.7 million rows, while the largest view has 9,490.

| Dashboard | Views | Content |
|---|---|---|
| 1. Mobility overview | `v_d1_hourly`, `v_d1_daily`, `v_d1_routes`, `v_d1_stations` | Riders by hour, date, route and station |
| 2. Congestion | `v_d2_speed`, `v_d2_segments` | Bus speed, and time lost at peak hours |
| 3. Demand and capacity | `v_d3_route_speed`, `v_d3_express_load`, `v_d3_group_hours`, `v_d3_places` | Riders and speed, express load, clusters |

A reader can filter a dashboard by borough or route type, and Tableau then has to calculate each average again. An average of averages would be wrong, so the views hold the sums that the averages are made of. For speed, for example, they hold total miles and total minutes, and Tableau divides them after filtering. Q9 needs no view. Its counting sites are matched with bus segments in Python (section 16.2.5), so Tableau reads the result file of that script.

### 15.3.6 Validation

We ran the eight queries and ten views on the complete data in MySQL 8.0. For this test we built a temporary full copy of the project database with the same schema and loading script (section 13.6). The script `python/run_q1_q3.py` then made 70 comparisons, and all of them matched. The queries are compared with the results that Pandas produced separately for section 16. For the views, the script checks that no row is repeated, that no riders or miles are lost in a join, and that the formulas for Tableau return the same values as the queries. The views for dashboard 2 also reproduce the results in section 15.1.

As in section 15.1.6, we had tested the same SQL earlier in DuckDB. The script compares every value of the 18 results between the two engines. They agree, with a largest difference of 0.001 from rounding. In MySQL, each query or view took from less than one second to 61 seconds.
