# 11. Data Transformation

## 11.1 Bus ridership and speeds

After cleaning, we reshaped the bus data so that it could be compared, joined and loaded into a database.

### 11.1.1 From two files to related tables

The speed data repeats each stop's name and coordinates in every row where the stop appears. We split the two sources into tables that store each fact once.

| Table | Rows | One row is |
|---|---|---|
| `calendar` | 365 | One date |
| `bus_routes` | 347 | One route |
| `bus_stops` | 3,210 | One stop |
| `bus_segments` | 5,165 | One route, direction, route type and pair of stops |
| `bus_segment_speeds` | 5,654,531 | One segment, month, day of the week and hour |
| `bus_ridership` | 3,039,373 | One route, date and hour |

Two more tables were created for the analysis: `bus_route_profile` (section 11.1.3) and `bus_hourly_share` (section 11.1.4).

The ridership data has no borough or route type, so we took both from the speed data. Boroughs were simple, because each route has one value. Route types needed a rule, because 114 routes run more than one type of service, such as Local and Limited. We labelled each route with the type that has the most bus trips.

### 11.1.2 Calculating speed

Speeds cannot be combined by taking their average. A row based on 2 trips would count as much as one based on 50, and slow journeys would be under-represented. We divided total distance by total time:

> speed = sum of (distance × trips) ÷ sum of (travel time × trips)

Route M1 on Madison Avenue shows the difference. From E 57 Street to E 95 Street, on Mondays at 18:00 in May, the data has two rows:

| Distance | Average time | Trips | Speed |
|---|---|---|---|
| 1.912 miles | 29.17 minutes | 20 | 3.93 mph |
| 1.912 miles | 13.22 minutes | 6 | 8.68 mph |

The simple average is 6.31 mph, although most of the buses moved at less than 4 mph. Our formula gives 4.50 mph for the 26 trips. Across the whole table, the simple average is 9.05 mph and the correct value is 8.27 mph.

This code combines the rows. It is slightly shortened here:

```python
work = frame.assign(total_miles=frame.miles * frame.trips,
                    total_minutes=frame.minutes * frame.trips)
out = work.groupby(SEGMENT + SLOT, as_index=False).agg(
    trips=("trips", "sum"), total_miles=("total_miles", "sum"),
    total_minutes=("total_minutes", "sum"))
out["speed_mph"] = out.total_miles / (out.total_minutes / 60)
```

The tables keep `total_miles` and `total_minutes`, so SQL and Tableau can apply the same formula to any group of rows.

### 11.1.3 Joining ridership and speed

Ridership is recorded by date and route. A speed is an average for a month, day of the week and hour, and each route has many segments. If we had joined the tables directly, every ridership row would have been repeated for each segment, and the same riders would have been counted many times.

We avoided this by bringing both tables to the same level before joining them:

1. Add up ridership by route, month, day of the week and hour.
2. Combine the speeds of all segments on a route to the same level.
3. Join the two tables, with one row matching one row.

The result, `bus_route_profile`, has 699,552 rows. Its total is still 398,414,042 riders, which confirms that the join counted nobody twice.

### 11.1.4 Normalisation

Routes differ greatly in size. On an average weekday, `M15+` carries about 20,500 riders and `M1` about 7,200, so a comparison of raw numbers mainly shows which route is bigger. We divided each hour's weekday riders by the route's weekday total. The 24 values for a route then add up to 1, and the daily patterns can be compared:

| Route | Riders per weekday | Share at 08:00 | Share at 17:00 |
|---|---|---|---|
| `M15+` | 20,518 | **12.3%** | 8.4% |
| `M1` | 7,178 | 8.6% | **11.0%** |

The shares show that `M15+` is used more in the morning and `M1` more in the late afternoon.

Min-max scaling and z-scores would also have put the routes on one scale. We chose shares because they have a direct meaning: the percentage of a route's riders who travel in that hour. The resulting table is the input for the clustering in question Q8.

### 11.1.5 Encoding and new features

| Feature | Created from | Why |
|---|---|---|
| `day_number`, 1 to 7 | Day name | Sorts days from Monday to Sunday, not alphabetically |
| `date_key`, such as 20230508 | Date | A short key that links tables |
| `day_type` | Date and federal holidays | Holidays do not behave like normal weekdays |
| `time_period`, six periods | Hour | Groups hours for comparison |
| `service_status` | Riders and bus trips | Explains zeros (section 10.1.4) |

Days have a natural order, so we encoded them as numbers. Boroughs and route types have no order, and numbers would have suggested one. They keep their names.

We took the peak periods from the data. An hour counts as peak if it carries at least 1.5 times an even share of weekday riders, where an even share is 1/24 of the day. This gives a morning peak from 07:00 to 08:59 and an afternoon peak from 14:00 to 18:59.

### 11.1.6 Output

The tables are saved as Parquet files, which are compact and keep each column's data type. They are the input for the SQL database. The [data dictionary](../documentation/data_dictionary.md) describes every column.
