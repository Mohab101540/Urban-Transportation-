# 15. SQL Queries and Analysis

## 15.1 Bus speed queries (Q4 and Q5)

The six queries are in `sql/q4_q5.sql`. They answer two questions: where and when are buses slowest, and how much speed do they lose at peak times?

### 15.1.1 Rules used in every query

- Speed is total distance divided by total time, never an average of speeds (section 11.1.2).
- Only weekdays are included.
- School routes are left out, because they run only around school hours.
- Two `Q60` segments with filler speeds are left out (section 10.1.6).

### 15.1.2 The queries

| Query | Question | Main SQL techniques |
|---|---|---|
| `q4_1` | Which boroughs are slowest, and when? | Inner joins, `CASE`, `GROUP BY` |
| `q4_2` | At what hour is each segment slowest? | CTEs, `ROW_NUMBER`, `HAVING` |
| `q4_3` | Which stretches of street are slowest? | `RANK`, `HAVING`, two joins to one table |
| `q5_1` | How much speed is lost in each peak? | Conditional `SUM`, `UNION ALL` |
| `q5_2` | Which segments lose the most time? | CTEs, `RANK`, `LIMIT` |
| `q5_3` | Is the loss widespread? | Window `SUM` over grouped rows |

### 15.1.3 Example: the slowest hour of each segment

A citywide average mixes different streets at different hours. This query avoids that by comparing each segment only with itself. It is shortened here, and the full version is in the repository.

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

- The first step calculates the speed of each segment in each hour. `HAVING` removes hours with fewer than 50 trips.
- The second step numbers the hours of each segment from slowest to fastest.
- The last step counts how often each hour comes first.

**Result:** 72% of the 3,195 segments are slowest in an hour starting between 14:00 and 17:00. Only 14% are slowest at 07:00 or 08:00.

### 15.1.4 Where buses are slowest

![Average weekday speed by borough and period](../outputs/eda/q4_speed_by_borough.png)

Manhattan routes average 5.3 mph in the afternoon peak, the lowest speed of any borough. The slowest stretch is 8 Avenue from W 34 Street to W 40 Street, at 3.0 mph.

### 15.1.5 How much speed is lost

Each segment's peak speed is compared with its own speed from 21:00 to 23:59, when streets are quieter.

| Borough | Lost in the morning peak | Lost in the afternoon peak |
|---|---|---|
| Manhattan | 20.5% | 29.6% |
| Brooklyn | 22.6% | 28.4% |
| Bronx | 21.3% | 28.0% |
| Queens | 20.1% | 25.0% |
| Other | 15.4% | 22.3% |
| Staten Island | 19.6% | 21.7% |

Overall, peak buses are 25% slower. On the weekdays of 2023, this added up to about 1.09 million bus-hours.

![Segments that lose the most bus time](../outputs/eda/q5_worst_segments.png)

The result depends partly on which quiet hours are used for comparison. Three other choices gave losses between 22% and 32%, so "about a quarter" is the fair summary.

### 15.1.6 Validation

Every query was recalculated separately in Pandas, and all 13 comparisons matched. The queries were run with DuckDB, which reads the cleaned files directly. They still have to be run in the project's MySQL database.
