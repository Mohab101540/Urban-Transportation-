# 9. Data Quality Assessment

## 9.1 Bus ridership and speeds

We assessed the bus data against five quality measures covered in the course. This section describes the problems. Section 10.1 explains how each one was handled.

| Measure | Question | Ridership | Speeds |
|---|---|---|---|
| Accuracy | Are the values right? | Good | Good, with some weak evidence |
| Completeness | Is anything missing? | Good, but zeros need care | Very good |
| Consistency | Do the values agree with each other? | Four route codes differ | Timestamps are wrong |
| Timeliness | Does it fit the period studied? | Full year | Full year, averaged by month |
| Believability | Can we trust it? | High | High, with a possible cut-off at 40 mph |

### 9.1.1 Accuracy

- The published speed equals distance divided by time in all but 1,387 rows (0.02%).
- 676,509 speed rows (12%) rest on fewer than 5 bus trips, so a single unusual journey can distort them.
- Two segments on route `Q60` show the same speed in every row, which real buses would not do.

### 9.1.2 Completeness

- Ridership has no empty cells and covers every hour of 2023.
- However, 1,465,361 ridership rows (39%) are zeros, and the data does not say whether a bus was running. This is a hidden form of missing data.
- In the speed data, only stop names and coordinates are missing: 2,192 rows, all from two stops.

### 9.1.3 Consistency

- Routes `Q6` to `Q9` are written `Q06` to `Q09` in the ridership data.
- In 86% of speed rows, the timestamp falls on a different day of the week from the one stated in the same row.
- One route, `BX18`, has riders but does not appear in the speed data.
- Every route has a single borough in the speed data, with no contradictions.

### 9.1.4 Timeliness

Both datasets cover all 12 months of 2023, the study year. Speeds are averages for each month, so they cannot describe a particular date, such as a day with a storm.

### 9.1.5 Believability

Both datasets come from the operator itself. We tested the ridership totals in a separate download, and they matched exactly (section 7.2).

August has about 50,000 more speed rows than other months. We checked whether buses were counted twice. They were not: August has 235,546 recorded trips per day, within the range of the other months (221,888 to 241,461).

### 9.1.6 Conclusion

The data is suitable for the project. Its main risks are not empty cells but **values that look correct and are not**: filler zeros, split rows and wrong timestamps. A routine check for blanks and duplicates would have missed or mishandled all three.
