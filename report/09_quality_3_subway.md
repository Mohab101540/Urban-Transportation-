# 9. Data Quality Assessment

## 9.3 Subway ridership and stations

We used the same five quality measures as for the bus data. This section describes the problems. Section 10.3 explains how each one was handled.

| Measure | Question | Ridership | Stations |
|---|---|---|---|
| Accuracy | Are the values right? | Very good, three wrong values | Good |
| Completeness | Is anything missing? | Good, but missing rows need care | Two stations missing |
| Consistency | Do the values agree with each other? | Good | Boroughs are written as codes |
| Timeliness | Does it fit the period studied? | Full year | Not dated |
| Believability | Can we trust it? | High | High |

### 9.3.1 Accuracy

- Riders are whole numbers of 1 or more in every row.
- Transfers are negative in 3 of 3,662,892 rows, all at one station on one morning.
- No row has more transfers than riders.

### 9.3.2 Completeness

- No cell in the ridership file is empty, so a check for blanks finds nothing wrong.
- However, 85,960 station-hours (2.3%) have **no row**. The file does not say whether nobody came or the station was closed.
- The long gaps are not spread evenly. After cleaning, 41,849 station-hours in gaps of more than 6 hours remain, and **88% of them are at weekends**, although weekends are only 29% of days.

| | Station-hours in long gaps |
|---|---|
| Monday to Friday | 0.19% |
| Saturday and Sunday | 3.40% |

This pattern would fit planned closures at weekends, but the data does not give a reason.

### 9.3.3 Consistency

- Boroughs are codes in the station list (`M`, `Bx`, `Bk`, `Q`, `SI`) and full names in the bus data.
- 19 Staten Island stations have no ridership. Only 2 of the 21 stations in the borough do, so Staten Island cannot be compared fairly with the others.
- Several stations share a short name. The display name, which includes the routes, is unique.

### 9.3.4 Timeliness

Ridership covers all 12 months of 2023, the study year. The two clock changes affect one hour each. 02:00 on 12 March did not exist and has no rows. 01:00 on 5 November happened twice, but each station has at most one row for it.

### 9.3.5 Believability

The data comes from the operator. We tested the totals in a separate download of one week at full detail, and every station-hour matched (section 7.2).

The highest values are also believable. The busiest hour is 20,055 riders at Grand Central-42 St at 17:00, where about 17,000 is usual for that hour.

### 9.3.6 Conclusion

The data is suitable for the project. As with the buses, the main risk is not empty cells. For buses, zeros appear where no bus ran. For the subway, **rows are absent where a zero should be**. The two datasets therefore need opposite treatment before they can be compared.
