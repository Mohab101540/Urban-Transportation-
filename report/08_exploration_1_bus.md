# 8. Data Exploration

## 8.1 Bus ridership and speeds

We explored the raw files with `python/explore_data.py` before writing any cleaning code. We wanted to know what one row represents, whether each row is unique, and whether the two bus datasets can be joined.

### 8.1.1 Size and structure

| | Bus ridership | Bus speeds |
|---|---|---|
| Rows | 3,723,000 | 5,809,047 |
| Columns | 4 | 22 |
| Routes | 425 codes | 346 |
| Time detail | Every hour of the year | Month, day of the week and hour |
| Place detail | Route only | Route, direction and pair of stops |

The size of the ridership table can be calculated exactly: 425 route codes × 365 days × 24 hours = 3,723,000. The table therefore has a row for every possible hour, including hours when a route does not run. This was our first sign that many of its zeros might not describe real demand.

The table also shows that the two datasets do not have the same level of detail. Ridership has exact dates but no locations within a route. Speeds have locations but no dates.

### 8.1.2 Range of values

| Column | Lowest | Highest |
|---|---|---|
| Riders on one route in one hour | 0 | 3,028 |
| Segment length | 0.02 miles | 26.13 miles |
| Average travel time | 0.03 minutes | 89.97 minutes |
| Average speed | 0.22 mph | 40.00 mph |
| Bus trips behind one row | 1 | 110 |

None of these values is negative or physically impossible. However, no speed is higher than 40 mph, which suggests that the publisher limits the values. Some averages also rest on a single bus trip, so they are weaker evidence than averages based on many trips.

### 8.1.3 What identifies a row

In the ridership data, the route and the hour identify each row, and no combination repeats.

The speed data was less simple. We expected the route, direction, stops, month, day and hour to identify a row, but 92,339 rows repeated a combination that already existed. The repeated rows had slightly different road distances, such as 1.351 and 1.353 miles between the same two stops. We had to find out whether they were duplicates before deciding what to do with them (section 10.1.5).

### 8.1.4 Can the two datasets be joined?

The route code is the only field that links ridership to speeds.

| Route codes | Routes that match | Share of riders |
|---|---|---|
| As published | 342 | 98.6% |
| After correcting four codes | 346 | 99.998% |

The published codes already match almost all riders. The four routes that failed to match were written differently in the two datasets, so the link could be repaired. This confirmed that demand and speed can be compared by route.
