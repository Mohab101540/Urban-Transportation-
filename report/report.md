---
title: Urban Transportation Analytics
subtitle: Buses, subway and traffic in New York City, 2023
author:
  - Youssef Selim, Muhab Mohamed, Vincent Sakr
  - Data Wrangling and Visualization, course project
  - "Instructor: Arafa Taher"
  - ESLSCA University
date: January 2027
---

# 1. Summary

We studied how many people use New York City's buses, how fast the buses move and how full they are. We used six public datasets for 2023. We cleaned them in Python, loaded 13.2 million rows into a MySQL database, answered nine questions with SQL and Python, and built three Tableau dashboards.

Buses are busiest at 07:00 on weekdays, but local buses are slowest at 15:00. At peak times buses are about 25% slower than late in the evening. Of 346 bus routes, 102 are both busy and slow for their type. Express buses fill 36% of their seats on average.

Operators should first repeat our measurements with newer data. After that, they should start with the few street segments that lose the most bus time.

# 2. Problem and questions

A bus operator has a limited budget and must choose which routes to fix. A slow route may need a bus lane. A full route needs more seats. The data needed for this choice is public, but riders, speeds and seats are in separate files that do not match each other. Our main question is:

> How do bus demand, bus speed and crowding interact across New York City, and where could operators act?

We split it into nine smaller questions.

| | Question |
|---|---|
| Q1 | At what hours and on what days do most people travel? |
| Q2 | How does demand change during the year? |
| Q3 | Which routes and stations are busiest? |
| Q4 | Where and when are buses slowest? |
| Q5 | How much speed do buses lose at peak times? |
| Q6 | Are busy routes also slow? |
| Q7 | Which express buses are full, and which are empty? |
| Q8 | Which daily patterns do routes and stations follow? |
| Q9 | Are buses slower when more vehicles pass? |

Three terms are used often. A **segment** is the part of a route between two stops where buses are timed. **Load** is the share of a bus's 55 seats that is taken at the point where the bus is fullest. **Peak** means 07:00 to 08:59 and 14:00 to 18:59 on weekdays.

# 3. Data

## 3.1 Sources

| | Dataset | Rows | One row is |
|---|---|---|---|
| S1 | Bus ridership (MTA, n.d.-a) | 3,723,000 | One route in one hour |
| S2 | Bus speeds (MTA, n.d.-b) | 5,809,047 | One segment, by month, weekday and hour |
| S3 | Express bus capacity (MTA, n.d.-c) | 49,336 | One express route and direction, by week, day type and hour |
| S4 | Subway ridership (MTA, n.d.-d) | 3,662,892 | One station in one hour |
| S5 | Subway stations (MTA, n.d.-e) | 445 | One station |
| S6 | Traffic counts (NYC DOT, n.d.) | 85,106 | One street site, usually for 15 minutes |

The Metropolitan Transportation Authority (MTA) runs the buses and the subway. The New York City Department of Transportation (NYC DOT) manages the streets. We chose 2023 because S3 covers only April to September of that year.

## 3.2 Collection

`python/download_data.py` downloads all six datasets from the official websites. It saves a checksum for each file, which is a code that changes if the file changes. All 135 files matched their checksums. We also downloaded one week in full detail and added it up ourselves. Every route-hour and station-hour matched the totals we had received.

## 3.3 Terms of use and privacy

All six datasets are open data, and their terms allow us to use them (State of New York, 2013; New York City Open Data, n.d.). They hold totals only, with no names, card numbers or single journeys.

# 4. Data cleaning

We loaded each file into Python with Pandas and checked its size, types, empty cells, repeated rows and extreme values. The worst problems looked like normal data, so a simple search for blanks would have missed them.

We marked doubtful rows and kept them where we could. We removed a row only if it held no information. We never filled a gap with an average, because nobody measured that number.

| Dataset | Rows before | Rows after | Why the number changed |
|---|---|---|---|
| Bus ridership | 3,723,000 | 3,039,373 | Empty filler rows removed |
| Bus speeds | 5,809,047 | 5,654,531 | Split rows combined |
| Express capacity | 49,336 | 49,336 | No change |
| Subway ridership | 3,662,892 | 3,707,003 | Missing hours added |
| Stations | 445 | 447 | Two tram stations added |
| Traffic counts | 85,106 | 85,106 | No change |

## 4.1 Missing values

In the bus ridership file, 39% of the rows are zero. A zero can mean that nobody got on, or that no bus was running. We used the speed data to tell the two apart, because it shows whether a bus ran on that route at that time.

| Case | Rows | What we did |
|---|---|---|
| Route code with no riders all year | 683,280 | Removed |
| 02:00 on 12 March, skipped by the clock change | 347 | Removed |
| Bus ran, nobody got on | 77,965 | Kept as a real zero |
| No bus recorded | 703,769 | Kept and marked `no_service_seen` |

This function sets the labels. NumPy checks whole columns at once, so three million rows need no loop:

```python
def service_status(ridership, bus_seen):
    return np.select(
        [(ridership > 0) & bus_seen, (ridership == 0) & bus_seen, ridership > 0],
        ["served", "no_riders", "riders_without_speed_data"], default="no_service_seen")
```

The subway file has the opposite problem. It leaves out hours without riders. We filled gaps of up to 6 hours with zero (44,111 rows). We left longer gaps empty (41,849 hours), because the station may have been closed. We tested limits of 3 and 12 hours as well. The sum of the stations' weekday averages changed by about 0.01%, and the 20 busiest stations stayed the same.

Two bus stops have no name or location anywhere in the data. We marked them and left them off the maps.

## 4.2 Repeated rows

154,516 speed rows looked like duplicates. We tested them before deleting anything. Of 91,992 groups that differ only in road distance, just 2 had the same times and trip counts. The rest were different buses in the same hour, so we combined them. Deleting them would have lost real trips.

Four traffic segments have two different counts for the same 15 minutes. They come from two recorders. We separated the recorders, marked the rows and left them out of Q9.

## 4.3 Wrong codes and values

Four bus routes are written `Q06` to `Q09` in one file and `Q6` to `Q9` in the other. We corrected 35,040 rows. Without this, all riders on these routes would have been lost when joining the files. After it, 99.998% of riders matched.

In 86% of the speed rows, the timestamp falls on a different weekday from the one written in the same row. We dropped the timestamp and kept the month, weekday and hour.

Three subway rows had negative transfers. We set them to zero. One traffic counter reported zero vehicles for 15 days. It may have been broken, so we marked it and left it out of Q9.

## 4.4 Data types

| Column | Before | After |
|---|---|---|
| Time | Text | Date key and hour, as whole numbers |
| Station ID | Numbers, plus `TRAM1` and `TRAM2` | Text |
| Location of a counter | Text, in feet | Latitude and longitude |

## 4.5 Outliers

We compared the two standard rules, the z-score and the interquartile range (IQR), with our own rule. Ours marks a speed that is more than 3 times above or below the normal speed (median) of the same segment.

| Rule | Speeds marked | On segments that are usually fast | Very slow buses found |
|---|---|---|---|
| Z-score above 3 | 83,999 | 85% | 0 |
| IQR, 1.5 times | 210,186 | 59% | 0 |
| **Our rule** | **4,021** | **13%** | **2,679** |

The standard rules mostly mark fast roads and find no slow buses. Our rule finds unusual speeds in both directions, so we used it. We kept the 4,021 rows, because a very slow bus can be real. Removing them would change the average speed of any hour by 0.07 mph at most.

We used the same idea for the subway. The largest outliers were at 161 St-Yankee Stadium and look like real events, so we kept them.

## 4.6 Checks after cleaning

The scripts compare totals before and after cleaning, and stop if they differ.

| Total | Before | After |
|---|---|---|
| Bus riders | 398,414,042 | 398,414,042 |
| Bus trips in the speed data | 84,995,552 | 84,995,552 |
| Subway and tram riders | 1,147,147,510 | 1,147,147,510 |
| Vehicles counted | 13,366,856 | 13,366,856 |

# 5. Data transformation

## 5.1 Aggregation

Speeds cannot simply be averaged, because a row with 2 trips would count as much as a row with 50. We divide total distance by total time. This example is route M1 on Madison Avenue, Mondays at 18:00 in May:

| Trips | Distance | Average time | Speed |
|---|---|---|---|
| 20 | 1.912 miles | 29.17 min | 3.93 mph |
| 6 | 1.912 miles | 13.22 min | 8.68 mph |

The simple average is 6.31 mph. The correct speed for all 26 trips is 4.50 mph. In Pandas:

```python
work = frame.assign(total_miles=frame.miles * frame.trips,
                    total_minutes=frame.minutes * frame.trips)
out = work.groupby(SEGMENT + SLOT, as_index=False).agg(
    trips=("trips", "sum"), total_miles=("total_miles", "sum"),
    total_minutes=("total_minutes", "sum"))
out["speed_mph"] = out.total_miles / (out.total_minutes / 60)
```

Load is weighted by trips for the same reason.

## 5.2 Joining riders and speeds

Riders are counted for a whole route, but speeds for each segment. A direct join would count every rider once per segment. We first added up both files by route, month, weekday and hour, and then joined them one row to one row. The total was still 398,414,042 riders.

## 5.3 Normalization

Big routes hide small ones. We divided each hour's riders by the daily total of the route or station, so its 24 values add up to 1. Route `M15+` has 12.3% of its riders at 08:00 and `M1` has 8.6%, although `M15+` carries almost three times as many people. These shares are the input for the clustering in section 7.4.

## 5.4 Encoding and new columns

| New column | Made from | Reason |
|---|---|---|
| `day_number`, 1 to 7 | Day name | Days have an order |
| `day_type` | Date and US federal holidays | Holidays are not normal weekdays |
| `time_period` | Hour | Groups the day into six periods |
| `direction`, such as N | `NB` or `N` | Both sources now use one code |

Boroughs and route types have no order, so we kept them as names.

# 6. Database and SQL

The cleaned data is in a MySQL 8.0 database with 17 tables and 13,246,378 rows. Each fact is stored once, except in three summary tables that save time. The tables are connected by 19 foreign keys.

![Database diagram](../outputs/database/er_diagram.png)

*Figure 1. The database. Blue tables describe things, and orange tables hold measurements and links.*

The database refuses wrong data. We tried to insert five bad rows, such as hour 24 and a load of 120%, and it rejected all five. After loading, we compared every table with its source file. All 283 comparisons matched.

We wrote 21 queries and 10 views for Tableau. They use joins, `CASE`, common table expressions (named steps inside a query) and window functions. The queries for Q6 first add up riders and speeds to one row per route, and then join them. The query below finds the slowest hour of each segment (Q4). It is slightly shortened:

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
                              ORDER BY speed_mph, hour) AS slow_place,
           COUNT(*) OVER (PARTITION BY segment_id) AS hours_served
    FROM hourly
)
SELECT hour, COUNT(*) AS segments
FROM ranked
WHERE slow_place = 1 AND hours_served >= 12
GROUP BY hour;
```

The first step gets the speed of each segment in each hour. The second puts the hours in order from slowest to fastest. The last one counts how often each hour is slowest. The result is that 72% of 3,195 segments are slowest between 14:00 and 17:59.

We checked the results from MySQL against separate calculations in Pandas. All 99 checks passed.

# 7. Analysis and results

We explored the data in Python with summary statistics and charts, and used SQL for the exact answers.

## 7.1 Demand (Q1 to Q3)

| Riders per day | Days | Mean | Median | Standard deviation |
|---|---|---|---|---|
| Bus, weekday | 249 | 1,277,606 | 1,290,014 | 110,508 |
| Bus, weekend | 105 | 685,842 | 665,572 | 101,793 |
| Bus, holiday | 11 | 752,431 | 710,860 | 244,848 |
| Subway, weekday | 249 | 3,616,778 | 3,629,773 | 320,904 |

![Weekday riders by hour](../outputs/eda/bus_subway_hourly_share.png)

*Figure 2. Buses are busiest at 07:00 and the subway at 17:00.*

Weekday bus demand is highest in May and 19% lower in December. In December, buses are 12% below their average month, while the subway is 1% above its own. The subway is quietest in August.

The busiest bus route is `Q58` with 6.6 million riders. The busiest station is Times Sq-42 St with 42.7 million. Just 63 of 347 bus routes carry half of all bus riders, and 63 of 428 stations carry half of all station riders.

## 7.2 Speed (Q4, Q5 and Q9)

![Bus speed by hour](../outputs/eda/bus_speed_by_hour.png)

*Figure 3. Local buses are slowest at 15:00, eight hours after demand is highest.*

The afternoon peak is the slowest time in every borough. Manhattan is slowest, at 5.3 mph. The slowest stretch is 8 Avenue from W 34 to W 40 Street, at 3.0 mph.

We compared the peak speed of each segment with its own speed from 21:00 to 23:59. Buses are 25% slower at peak times. Over the year this adds up to 1.09 million bus-hours, where one bus-hour is one bus running for one hour. With other quiet hours, the loss is between 22% and 32%. The worst tenth of the segments holds 31% of the lost time.

Vehicle counts explain only part of this. At 20 counting sites, buses are faster at night, when few vehicles pass. During the day the link is weak: the typical rank correlation is -0.26, where -1 is a perfect opposite link and 0 is no link.

## 7.3 Busy, slow and full (Q6 and Q7)

We call a route busy and slow if it has more riders and a lower speed than the median of its type. Of the 346 routes with both riders and speeds, 102 are busy and slow, and they carry 47.6% of bus riders. Busy local routes tend to be slower (rank correlation -0.35). Busy express routes do not (0.18).

Only 5 of 158 express route directions reach 70% of their seats, even in their fullest hour: `SIM8`, `BXM7`, `SIM1C` and `SIM4C` southbound, and `BM2` westbound. The emptiest over the whole weekday are `BXM4` southbound (13.9%), and `QM40` and `QM12` eastbound (both 14.2%).

In Queens, morning buses are 34% full going west and 6% full going east. An almost empty bus may be the return trip of a fuller one.

## 7.4 Daily patterns (Q8)

We grouped routes and stations by their hourly shares with K-means from Scikit-learn. We left out places with fewer than 250 riders per weekday, because a few people can change their pattern. We chose the number of groups with the elbow and silhouette methods. For stations the two methods disagreed (3 and 2). We chose 3, because the third group cuts the unexplained difference between stations from 42% to 29%.

| Group | Places | Main pattern |
|---|---|---|
| Bus, all-day | 256 | Riders through the whole day |
| Bus, peak-only | 57 | 95% of riders in the hours around the two peaks |
| Station, morning | 187 | Busiest at 07:00, mostly outside Manhattan |
| Station, two-peak | 138 | Busy in the morning and the evening |
| Station, evening | 101 | Busiest at 17:00, mostly in Manhattan |

When we split the year into two halves, 99.4% of the routes and 96.5% of the stations stayed in the same group.

# 8. Dashboards

The Tableau workbook has three dashboards for a transport planner. All three have the same layout: filters and four main numbers at the top, charts below, and a note with the limits. We chose each chart for its question. For example, heatmaps show the busiest hours, maps show places and sorted bars show rankings. On dashboard 1, blue is always bus and orange is always subway. Pointing at a mark shows its exact value. We compared the main numbers with the SQL and Python results, and they matched.

![Dashboard 1](../tableau/dashboard1.png)

*Figure 4. Dashboard 1 shows demand. Eight of the ten busiest stations are in Manhattan, but only one of the ten busiest bus routes is.*

![Dashboard 2](../tableau/dashboard2.png)

*Figure 5. Dashboard 2 shows speed. The afternoon peak is the darkest column in every borough.*

![Dashboard 3](../tableau/dashboard3.png)

*Figure 6. Dashboard 3 shows busy and slow routes, express seats and daily patterns.*

We also made a web version that opens in any browser without Tableau (`web_dashboard/index.html`).

# 9. What operators should do

1. Measure again with newer data. Since January 2025 drivers pay to enter part of Manhattan, and Queens has had a new bus network since September 2025 (Office of the New York City Comptroller, 2025; MTA, 2025). Our scripts can be used again for another year.
2. Study the segments that lose the most time. The top five are on `Q44+`, `M15+` (both directions), `BX12+` and `B35`. The worst one, on `Q44+`, lost 3,994 bus-hours in 2023. The `M15` already had traffic signals that help buses by 2017 (NYC DOT, 2017), so it may need something else.
3. Check that bus lanes work from 14:00 to 18:59. On 77% of the segments, the afternoon loss is bigger than the morning loss.
4. Plan express seats by direction and hour. The average load hides both the full buses and the empty ones.

# 10. Limits

- All the data is historical. We have no live data, and one year cannot show if the patterns repeat.
- Only riders who paid are counted. The MTA estimates that more than 40% of bus riders do not pay (Office of the New York City Comptroller, 2025).
- Slow buses do not prove heavy traffic. The travel time also includes stops, where passengers get on.
- Seats are known for express buses only, from April to September.
- Q9 uses 20 sites, with none in Queens or Staten Island.
- Our results show what happens together. They do not prove causes.

# 11. Conclusion

Busy, slow and full are three different problems. They happen on different routes and at different hours, so an operator needs to check all three before choosing what to fix. After measuring again, the clearest place to act is weekday afternoons, on the small group of segments that loses the most time.

Wrong route codes, split rows and unclear zeros gave no error message, but each one would have changed the results. That is why we spent so much of the project on cleaning.

# 12. References

- Metropolitan Transportation Authority. (n.d.-a). *MTA bus hourly ridership: 2020-2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/kv7t-n8in
- Metropolitan Transportation Authority. (n.d.-b). *MTA bus route segment speeds: 2023 - 2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/58t6-89vi
- Metropolitan Transportation Authority. (n.d.-c). *MTA express bus capacity: April 2023 - September 2023* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/4tpr-3bvc
- Metropolitan Transportation Authority. (n.d.-d). *MTA subway hourly ridership: 2020-2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/wujg-7c2s
- Metropolitan Transportation Authority. (n.d.-e). *MTA subway stations and complexes* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/5f5g-n3cz
- Metropolitan Transportation Authority. (2025, September 3). *MTA fully implements Queens bus network redesign* [Press release]. Mass Transit. https://www.masstransitmag.com/bus/press-release/55313893/metropolitan-transportation-authority-ny-mta-mta-fully-implements-queens-bus-network-redesign
- New York City Department of Transportation. (n.d.). *Automated traffic volume counts* [Data set]. NYC Open Data. Retrieved December 27, 2026, from https://data.cityofnewyork.us/d/7ym2-wayt
- New York City Department of Transportation. (2017, July 24). *DOT releases status report on "Transit Signal Priority" technology used to speed MTA buses* [Press release]. https://www.nyc.gov/html/dot/html/pr2017/pr17-055.shtml
- New York City Open Data. (n.d.). *Frequently asked questions*. Retrieved December 27, 2026, from https://www.nyc.gov/opendata/get-started/FAQs
- Office of the New York City Comptroller. (2025, April 10). *Behind schedule: How New York City's bus system slow rolls riders*. https://comptroller.nyc.gov/reports/behind-schedule-how-new-york-citys-bus-system-slow-rolls-riders
- State of New York. (2013). *OPEN-NY terms of use*. https://data.ny.gov/download/77gx-ii52/application/pdf

# Appendix: Code

All code, queries, dashboards and results are on GitHub, with the full history of changes: https://github.com/Mohab101540/Urban-Transportation-

| Folder | What is in it |
|---|---|
| `python` | Download, cleaning, analysis and checks |
| `sql` | Database tables, 21 queries and 10 views |
| `tableau` | The workbook with the three dashboards |
| `tests` | Automatic tests of the cleaning rules and results |
| `documentation` | Description of every table and column |
| `report_details` | Longer notes on every step, and the [commands to repeat the project](../report_details/25_appendices.md) |
