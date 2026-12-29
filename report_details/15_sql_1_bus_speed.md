# 15. SQL Queries and Analysis

## 15.1 Bus speed queries (Q4 and Q5)

Q4 asks where and when buses are slowest. Q5 asks how much speed they lose at peak times. Six queries in `sql/q4_q5.sql` answer the two questions.

### 15.1.1 Rules used in every query

All six queries use weekdays only and calculate speed as total distance divided by total time (section 11.1.2). They leave out school routes, which run only around school hours, and the two `Q60` segments with doubtful speeds (section 10.1.6).

### 15.1.2 The queries

| Query | Question | Main SQL techniques |
|---|---|---|
| `q4_1` | Which boroughs are slowest, and when? | Inner joins, `CASE`, `GROUP BY` |
| `q4_2` | At what hour is each segment slowest? | CTEs, `ROW_NUMBER`, `HAVING` |
| `q4_3` | Which stretches of street are slowest? | `RANK`, `HAVING`, two joins to one table |
| `q5_1` | How much speed is lost in each peak? | Conditional `SUM`, `UNION ALL` |
| `q5_2` | Which segments lose the most time? | CTEs, `RANK`, `LIMIT` |
| `q5_3` | Is the loss widespread? | Window `SUM` over grouped rows |

A CTE, or common table expression, is a named step inside a query. We used CTEs to keep the longer queries readable.

### 15.1.3 Example: the slowest hour of each segment

Buses use different streets at different hours, so a citywide average can change simply because the mix of streets changes. Query `q4_2` avoids this problem by comparing each segment only with itself. It is shortened here, and the full version is in the repository.

```sql
WITH hourly AS (
    SELECT segment_id, hour,
           SUM(total_miles) / (SUM(total_minutes) / 60) AS speed_mph
    FROM bus_segment_speeds
    WHERE day_number <= 5
    GROUP BY segment_id, hour
    HAVING SUM(trips) >= 50
),
ranked AS (
    SELECT segment_id, hour,
           ROW_NUMBER() OVER (PARTITION BY segment_id
                              ORDER BY ROUND(speed_mph, 4), hour) AS slow_place,
           COUNT(*) OVER (PARTITION BY segment_id) AS hours_served
    FROM hourly
)
SELECT hour, COUNT(*) AS segments
FROM ranked
WHERE slow_place = 1 AND hours_served >= 12
GROUP BY hour;
```

The first step calculates the speed of each segment in each hour, and `HAVING` removes hours with fewer than 50 trips. The second step numbers the hours of each segment from slowest to fastest. The final step keeps segments with at least 12 hours of data and counts how often each hour comes first.

Of the 3,195 segments, 72% are slowest in an hour starting between 14:00 and 17:00. Only 14% are slowest at 07:00 or 08:00.

### 15.1.4 Where buses are slowest

![Average weekday speed by borough and period](../outputs/eda/q4_speed_by_borough.png)

The afternoon peak is the slowest period in every borough. Manhattan has the lowest speed, 5.3 mph. The slowest stretch in the city is 8 Avenue from W 34 Street to W 40 Street, where buses average 3.0 mph.

### 15.1.5 How much speed is lost

We compared each segment's peak speed with its own speed between 21:00 and 23:59. Service still runs at that time, but demand is much lower.

| Borough | Lost in the morning peak | Lost in the afternoon peak |
|---|---|---|
| Manhattan | 20.5% | 29.6% |
| Brooklyn | 22.6% | 28.4% |
| Bronx | 21.3% | 28.0% |
| Queens | 20.1% | 25.0% |
| Other | 15.4% | 22.3% |
| Staten Island | 19.6% | 21.7% |

"Other" holds 22 routes that the publisher does not place in one borough.

Over both peaks, buses are 25% slower than in the late evening. On the weekdays of 2023, the difference added up to about 1.09 million bus-hours. A bus-hour is one bus in operation for one hour.

![Segments that lose the most bus time](../outputs/eda/q5_worst_segments.png)

The figure of 25% depends on the hours chosen for comparison. We repeated the calculation with three other quiet periods and found losses between 22% and 32%. We therefore describe the loss as about a quarter.

### 15.1.6 Validation

We ran the six queries in the project's MySQL database and recalculated their results separately in Pandas. All 13 comparisons matched. We had written and tested the queries earlier in DuckDB, a database engine that reads the cleaned files directly, and its results were also the same. Each query took between 5 and 11 seconds in MySQL, on a table of 5.65 million speed rows.
