# Phase 4: bus speed queries (Q4 and Q5)

Owner: Mohab. Queries: [q4_q5.sql](../sql/q4_q5.sql). Results: [outputs/sql](../outputs/sql/).

Each query has a comment with its question, method and limits.

## 1. How it was tested

The queries are written for MySQL 8.0, but **they have not been run in MySQL yet**. That needs the project database. Until then:

- DuckDB runs the same SQL file directly on the cleaned Parquet tables.
- `python/run_q4_q5.py` recalculates every query in Pandas and compares the results. All 13 comparisons match.
- A parser (`sqlglot`) accepts all six queries as MySQL syntax.

Once the database is loaded, the MySQL results must match the files in `outputs/sql/`.

## 2. Q4: where and when are buses slowest?

![Average weekday speed by borough and period](../outputs/eda/q4_speed_by_borough.png)

- **When:** the PM peak (14:00-18:59) is the slowest period in every borough. Compared only with itself, **72% of street segments are slowest in an hour starting at 14:00 to 17:00**. Only 14% are slowest at 07:00 or 08:00.
- **Where:** Manhattan routes are slowest from early morning to evening, at **5.3 mph** in the PM peak. Staten Island routes are fastest.
- **Slowest stretches:** 8 Avenue from W 34 St to W 40 St averages **3.0 mph** on weekdays. Four of the slowest 20 are on E 125 Street and three are on W 42 Street.

"Other" holds 22 routes that the publisher does not place in one borough, such as `Q44+`.

## 3. Q5: how much speed is lost at peak times?

Each segment is compared with its own speed from 21:00 to 23:59.

- Peak buses are **25% slower** than late-evening buses on the same segments. Over the weekdays of 2023 that adds up to about **1.09 million bus-hours**.
- The PM peak loses more speed than the AM peak in every borough. Manhattan loses the most, at 30% in the PM peak.
- The loss is widespread: 99% of measured segments are slower at peak, and 69% lose at least a fifth of their speed.
- It is also uneven: the worst 10% of segments account for 31% of the lost time.

![Segments that lose the most bus time](../outputs/eda/q5_worst_segments.png)

The most time is lost on `Q44+` from Main Street to Merrick Boulevard: about 17 minutes per peak trip. The largest percentage loss in the top 20 is `M1` on 5 Avenue (58%).

### Does the baseline matter?

| Late or early hours used as the baseline | Speed lost at peak | Worst 20 segments in common |
|---|---|---|
| **21:00-23:59 (ours)** | **25%** | - |
| 20:00-23:59 | 22% | 18 |
| 22:00-23:59 | 28% | 16 |
| 05:00-05:59 | 32% | 11 |

The conclusion holds, but the exact figure depends on the baseline. Report it as "about a quarter", with the range 22% to 32%.

## 4. Limits

- **Slow buses are not proof of traffic.** Times include stops, so more passengers at peak also slow buses down.
- Late evening is not free-flowing traffic, so the loss is likely to be understated.
- Q5 covers 2,991 segments and 86% of peak trips. The rest have too few late buses to compare.
- The worst-segments list ranks total hours, so it favours long segments with many buses. Use percent or minutes per trip to compare streets fairly.
- Borough is the route's home borough, not the location of the stop.
- Two `Q60` segments are left out, because their published speed never changes. It is probably a filler value.
- Weekdays include public holidays, because the speed data has no dates.
- Express routes are left out of the borough chart. They use highways and run mostly at peak times.
- Some ends of routes may include waiting time. One listed stretch (`Q48`) starts and ends at stops with the same name.

## 5. Run it

```powershell
.venv\Scripts\python.exe python\run_q4_q5.py
```
