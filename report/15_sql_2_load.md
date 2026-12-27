# 15. SQL Queries and Analysis

## 15.2 Busy routes and express load (Q6 and Q7)

Q6 asks whether busy bus routes are also slow. Q7 asks which express routes run fullest and emptiest, by hour and direction. Seven queries in `sql/q6_q7.sql` answer them.

### 15.2.1 Rules used in every query

**Riders and speed are never joined directly.** Riders are recorded for a whole route, while speed is recorded for each stretch between two stops. If daily riders were joined to the segments, a route with 20 segments would have its riders counted 20 times. The Q6 queries therefore add up each side to one row per route, and only then join them.

**Speed and load are weighted.** Speed is total distance divided by total time (section 11.1.2). Load is weighted by the number of measured trips (section 11.2), so an hour with 50 buses counts more than an hour with one.

**Routes are compared with their own type.** Express buses use highways, so they would look quick next to a local bus for the wrong reason.

**An hour needs 30 measured trips to be ranked.** Without this rule, the fullest hour would be `SIM7` northbound at 13:00, with a load of 100%, measured on a single bus. The rule removes 389 of 1,604 weekday cells but keeps 98.8% of the trips.

Q6 uses all Mondays to Fridays, including holidays, because the speed data cannot separate them. Q7 covers April to September 2023 and 79 express routes.

### 15.2.2 The queries

| Query | Question | Main SQL techniques |
|---|---|---|
| `q6_1` | Which routes are busy and slow? | CTEs, `ROW_NUMBER` for a median, `CASE` |
| `q6_2` | Are busier routes slower than quieter ones? | `NTILE`, conditional `SUM` |
| `q6_3` | Are buses slower in busy hours? | Two grouped CTEs, `RANK` |
| `q7_1` | Which routes are fullest and emptiest over the day? | `RANK` in both directions |
| `q7_2` | At what hour is each route fullest and emptiest? | `HAVING`, `ROW_NUMBER`, `CASE` in `MAX` |
| `q7_3` | How does the load change through the day? | Weighted `SUM`, `GROUP BY` |
| `q7_4` | Which direction is fuller in each peak? | CTE, `HAVING` |

### 15.2.3 Example: a median in MySQL

MySQL has no function for a median. Query `q6_1` numbers the routes of each type from the lowest to the highest value and takes the middle one. If the number of routes is even, it averages the two in the middle. This is the step for speed:

```sql
SELECT route_type,
       AVG(CASE WHEN speed_place IN (FLOOR((routes_in_type + 1) / 2),
                                     CEIL((routes_in_type + 1) / 2))
                THEN speed_mph END) AS median_speed
FROM routes
GROUP BY route_type;
```

A route is called busy and slow if it has more riders than the median of its type and a lower speed than the median of its type.

### 15.2.4 Results for Q6

**102 of 346 routes are busy and slow, and they carry 47.6% of the riders.** By chance alone, about a quarter of the routes would fall into this group, so 29% is only slightly more. The answer depends on the type of route:

| Route type | Routes | Quieter half | Busier half | Difference | Rank correlation |
|---|---|---|---|---|---|
| Local | 226 | 8.47 mph | 7.06 mph | -16.6% | -0.35 |
| Limited | 21 | 12.19 mph | 7.95 mph | -34.8% | -0.69 |
| SBS | 20 | 9.94 mph | 8.39 mph | -15.5% | -0.01 |
| Express | 79 | 13.09 mph | 14.11 mph | +7.8% | 0.18 |

The rank correlation runs from -1 to 1. A negative value means that routes with more riders tend to be slower.

- **Local:** busier routes tend to be slower, but the link is moderate. It is negative in every borough, from -0.19 in Queens to -0.51 in Manhattan, so it does not come only from comparing one borough with another.
- **Limited:** the link is stronger, but there are only 21 routes.
- **SBS:** the two measures disagree, so 20 routes are too few for a conclusion.
- **Express:** busier routes are not slower.

Busy local routes that are also slow include `B41`, `B35`, `Q23` and `M15`. The busiest one of all types is `M15+` in Manhattan, with 20,145 riders a day at 7.7 mph. This average covers every Monday to Friday, including holidays, so it is lower than the one in section 16.3.1.

Query `q6_3` shows that the busiest hour is not the slowest. Local routes carry most riders at 07:00, at 7.3 mph, but are slowest at 15:00, at 6.3 mph.

### 15.2.5 Results for Q7

| Fullest hours | Hour | Load | Trips |
|---|---|---|---|
| `SIM8` southbound | 13:00 | 82.4% | 99 |
| `BXM7` southbound | 04:00 | 78.0% | 81 |
| `SIM1C` southbound | 06:00 | 75.9% | 116 |
| `BM2` westbound | 05:00 | 72.5% | 228 |
| `SIM4C` southbound | 13:00 | 72.0% | 142 |

These are the only five of 158 route directions that reach 70% in their fullest hour. The first place depends on the minimum number of trips. With 100 trips instead of 30, `SIM8` drops out and `SIM1C` leads with 75.9%.

Over the whole weekday, `SIM24` northbound is fullest, at 55.7%, and `BXM4` southbound is emptiest, at 13.9%. Section 16.2 describes the patterns.

### 15.2.6 Validation

The script `python/run_q6_q7.py` runs all seven queries in the project's MySQL 8.0 database with the complete data. It then calculates the same results in Pandas, without using the SQL. The script also applies the Tableau formulas to the views `v_d3_route_speed` and `v_d3_express_load`, so that dashboard 3 will show the same values. All 16 comparisons match.

Unlike section 15.1, these queries keep school trips and the two `Q60` segments with doubtful speeds, because the riders of a route include all of its trips. Leaving out either of them does not move any route into or out of the busy and slow group.

### 15.2.7 Limits

A slow and busy route is not proof of traffic. Boarding many passengers also takes time, and busy routes often run in dense areas. The queries show which routes combine both problems, and not why.
