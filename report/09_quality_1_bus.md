# 9. Data Quality Assessment

## 9.1 Bus ridership and speeds

We assessed the two bus datasets against five quality measures from the course. This section measures the problems, and section 10.1 explains what we did about them.

| Measure | Question | Ridership | Speeds |
|---|---|---|---|
| Accuracy | Are the values right? | Good | Good, with some weak evidence |
| Completeness | Is anything missing? | Good, but zeros need care | Very good |
| Consistency | Do the values agree with each other? | Four route codes differ | Timestamps are wrong |
| Timeliness | Does it fit the period studied? | Full year | Full year, averaged by month |
| Believability | Can we trust it? | High | High, with a possible limit at 40 mph |

### 9.1.1 Accuracy

We could test the published speeds because the same rows also give distance and travel time. The published speed differs from distance divided by time by more than 1% in only 1,387 rows (0.02%).

A larger concern is how much evidence supports each average. In 676,509 speed rows (12%), the average comes from fewer than 5 bus trips, so one unusual journey can change it. We also found two segments on route `Q60` with the same speed in every row. Real buses do not run at one constant speed all year, so these values are probably placeholders.

### 9.1.2 Completeness

Ridership has no empty cells and covers every hour of 2023. However, 1,465,361 of its rows (39%) are zero, and the data does not say whether a bus was running at the time. A zero could mean that nobody boarded or that there was no service. In effect, the information about service is missing even though the cell is filled.

In the speed data, only stop names and coordinates are missing. The gap affects 2,192 rows, all of them from two stops.

### 9.1.3 Consistency

The two datasets write four routes differently: `Q06` to `Q09` in the ridership data and `Q6` to `Q9` in the speed data. One other route, `BX18`, has riders but never appears in the speed data.

The speed data also contradicts itself. In 86% of its rows, the timestamp falls on a different day of the week from the one stated in the same row. The borough column has no such problem, because every route has one borough value throughout.

### 9.1.4 Timeliness

Both datasets cover all 12 months of 2023, the year we study. Because speeds are monthly averages, they cannot show what happened on a particular date, such as the day of a storm.

### 9.1.5 Believability

Both datasets come from the MTA, which runs the buses. The portal's ridership totals also matched the ones we calculated from the detailed data (section 7.2).

One pattern in the speed data needed an explanation. August has about 50,000 more rows than the other months, which could mean that some buses were counted twice. We compared the number of recorded trips per day to find out. August has 235,546, within the range of the other months (221,888 to 241,461), so the extra rows do not add extra buses.

### 9.1.6 Assessment

The data is suitable for the project, but a standard check for blanks and duplicates would not have been enough. The most serious problems are zeros without a clear meaning, repeated rows that look like duplicates, and timestamps that contradict the stated day. All of them contain ordinary-looking values.
