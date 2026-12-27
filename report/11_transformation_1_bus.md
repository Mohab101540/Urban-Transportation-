# 11. Data Transformation

## 11.1 Bus ridership and speeds

After cleaning, the bus data was reshaped so that it could be compared, joined and loaded into a database. This section explains each step and why it was needed.

### 11.1.1 From two files to related tables

The speed data repeats each stop's name and coordinates in every row where it appears. We split the two sources into tables that store each fact once.

| Table | Rows | One row is |
|---|---|---|
| `calendar` | 365 | One date |
| `bus_routes` | 347 | One route |
| `bus_stops` | 3,210 | One stop |
| `bus_segments` | 5,165 | One route, direction, route type and pair of stops |
| `bus_segment_speeds` | 5,654,531 | One segment, month, day of the week and hour |
| `bus_ridership` | 3,039,373 | One route, date and hour |

Two more tables are prepared for analysis: `bus_route_profile` (section 11.1.3) and `bus_hourly_share` (section 11.1.4).

The ridership data has no borough or route type, so both were taken from the speed data. Every route has one borough value. However, 114 routes run more than one type of service, such as Local and Limited, so each route is labelled with the type that has the most bus trips.

### 11.1.2 Calculating speed correctly

Speeds cannot simply be averaged. A row based on 2 trips would count as much as one based on 50, and slow journeys would be under-represented. We used total distance divided by total time:

> speed = sum of (distance × trips) ÷ sum of (travel time × trips)

**Example.** For route M1 on Madison Avenue, from E 57 Street to E 95 Street, on Mondays at 18:00 in May, the data has two rows:

| Distance | Average time | Trips | Speed |
|---|---|---|---|
| 1.912 miles | 29.17 minutes | 20 | 3.93 mph |
| 1.912 miles | 13.22 minutes | 6 | 8.68 mph |

A simple average gives 6.31 mph. The correct speed for the 26 trips is **4.50 mph**. Across the whole table, the simple average is 9.05 mph and the correct one is 8.27 mph.

This is the code that combines the rows, slightly shortened:

```python
work = frame.assign(total_miles=frame.miles * frame.trips,
                    total_minutes=frame.minutes * frame.trips)
out = work.groupby(SEGMENT + SLOT, as_index=False).agg(
    trips=("trips", "sum"), total_miles=("total_miles", "sum"),
    total_minutes=("total_minutes", "sum"))
out["speed_mph"] = out.total_miles / (out.total_minutes / 60)
```

The tables keep `total_miles` and `total_minutes`, so SQL and Tableau can repeat the same calculation at any level.

### 11.1.3 Joining ridership and speed

The two datasets have different levels of detail. Ridership is recorded by date, while a speed is an average for a month, day of the week and hour. A route also has many segments. Joining them directly would **count the same riders many times**.

We therefore brought both to the same level first:

1. Add ridership up by route, month, day of the week and hour.
2. Combine the speeds of all segments on a route to the same level.
3. Join the two, with one row matching one row.

The result, `bus_route_profile`, has 699,552 rows. Its total is still 398,414,042 riders, which confirms that nobody was counted twice.

### 11.1.4 Normalisation

Routes differ greatly in size: `M15+` carries about 20,500 riders on an average weekday and `M1` about 7,200. Comparing raw numbers would only show which route is bigger.

We divided each hour's weekday riders by the route's weekday total, so the 24 values for a route add up to 1. The daily patterns can then be compared:

| Route | Riders per weekday | Share at 08:00 | Share at 17:00 |
|---|---|---|---|
| `M15+` | 20,518 | **12.3%** | 8.4% |
| `M1` | 7,178 | 8.6% | **11.0%** |

`M15+` is busier in the morning and `M1` in the evening, which the raw totals hide.

We chose shares over min-max or z-score scaling because a share has a direct meaning: the percentage of a route's riders who travel in that hour. The table is the input for the clustering in question Q8.

### 11.1.5 Encoding and new features

| Feature | Created from | Why |
|---|---|---|
| `day_number`, 1 to 7 | Day name | Sorts days from Monday to Sunday, not alphabetically |
| `date_key`, such as 20230508 | Date | A short key that links tables |
| `day_type` | Date and federal holidays | Holidays do not behave like normal weekdays |
| `time_period`, six periods | Hour | Groups hours for comparison |
| `service_status` | Riders and bus trips | Explains zeros (section 10.1.4) |

Days are encoded as ordered numbers because they have a natural order. Boroughs and route types have no order, so they keep their names and were not given numbers that would imply one.

**The peak periods come from the data.** An hour counts as peak if it carries at least 1.5 times an even share of weekday riders, where an even share is 1/24 of the day. This gives a morning peak of 07:00-08:59 and an afternoon peak of 14:00-18:59. Together, these seven hours carry 55% of weekday riders.

### 11.1.6 Output

The tables are saved as Parquet files, which are compact and keep each column's data type. The [data dictionary](../documentation/data_dictionary.md) describes every column. These files are the input for the SQL database.
