# 8. Data Exploration

## 8.1 Bus ridership and speeds

Before cleaning anything, we explored the raw files with `python/explore_data.py`. The aim was to learn what one row means, whether rows are unique, and whether the two bus datasets can be joined.

### 8.1.1 Size and structure

| | Bus ridership | Bus speeds |
|---|---|---|
| Rows | 3,723,000 | 5,809,047 |
| Columns | 4 | 22 |
| Routes | 425 codes | 346 |
| Time detail | Every hour of the year | Month, day of the week and hour |
| Place detail | Route only | Route, direction and pair of stops |

The ridership row count has a simple explanation: 425 route codes × 365 days × 24 hours = 3,723,000. The table therefore has a row for **every** possible hour, including hours when a route does not run. This was the first sign that many zeros were not real (section 10.1.4).

### 8.1.2 Range of values

| Column | Lowest | Highest |
|---|---|---|
| Riders on one route in one hour | 0 | 3,028 |
| Segment length | 0.02 miles | 26.13 miles |
| Average travel time | 0.03 minutes | 89.97 minutes |
| Average speed | 0.22 mph | 40.00 mph |
| Bus trips behind one row | 1 | 110 |

No value is negative or impossible, but the extremes needed attention. Speeds stop just below 40 mph, which looks like a cut-off set by the publisher, and a speed based on a single trip is weak evidence.

### 8.1.3 What identifies a row

In ridership, a route and an hour identify each row, with no repeats.

Speeds were less simple. We expected the route, direction, stops, month, day and hour to be enough, but 92,339 rows repeated that combination. The rows differed slightly in road distance, such as 1.351 and 1.353 miles for the same two stops. Section 10.1.5 explains how we tested whether they were duplicates.

### 8.1.4 Can the two datasets be joined?

| Route codes | Routes that match | Share of riders |
|---|---|---|
| As published | 342 | 98.6% |
| After correcting four codes | 346 | 99.998% |

### 8.1.5 What exploration changed

Exploring the full year proved some of our early assumptions wrong:

| We assumed | The data showed |
|---|---|
| Stops, month, day and hour identify a speed row | Road distance is also needed |
| Missing coordinates could be filled in from other rows | Two stops have no coordinates anywhere |
| A zero means that nobody travelled | Many zeros are filler for hours without service |

We corrected the plan before writing the cleaning code.
