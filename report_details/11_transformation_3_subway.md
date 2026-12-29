# 11. Data Transformation

## 11.3 Subway ridership and stations

After cleaning, the subway data was reshaped to match the bus tables, so both can be loaded into one database and compared.

### 11.3.1 Tables

| Table | Rows | One row is |
|---|---|---|
| `station_complexes` | 447 | One station |
| `subway_ridership` | 3,707,003 | One station, date and hour |
| `station_hourly_share` | 428 | One station with ridership |

Station names and coordinates are stored once, in `station_complexes`. The ridership table refers to them by ID.

### 11.3.2 Matching the bus data

| Feature | Created from | Why |
|---|---|---|
| `date_key`, such as 20230508 | Timestamp | Links to the same `calendar` table as the buses |
| `hour`, 0 to 23 | Timestamp | Same definition as the buses |
| `borough`, full name | Borough code | One borough filter can serve both |
| `is_filled` | Length of the gap | Separates counted values from added zeros |
| `mode`, `has_ridership` | Station and ridership files | Allow trams and stations without data to be filtered |

Day types and holidays are not stored again. They come from the shared `calendar` table, so the bus and subway results always use the same definition.

### 11.3.3 Averages when hours are missing

Because closed hours have no row, dividing by every weekday would count a closed station as an empty one. For each station and hour, we average only over the weekdays that have a row:

```python
mean = weekday_rows.pivot_table(index="complex_id", columns="hour",
                                values="ridership", aggfunc="mean")
per_day = mean.sum(axis=1)
share = mean.div(per_day, axis=0).add_prefix("hour_")
```

**Example.** Norwood-205 St is the station that this affects most:

| Method | Riders per weekday |
|---|---|
| Divide by all 249 weekdays | 4,243 |
| **Average the hours that have a row (used)** | **4,443** |

The first method would understate this station by 4.5%.

This average describes a station's **typical** weekday. Citywide figures answer a different question: how many riders were really carried. For those, we add up all riders and divide by the number of days, which gives 3,624,492 riders per weekday. This includes the two tram stations. Sections 16.1.5 and 17.3.1 leave them out to compare the subway with buses, which gives 3,616,778.

### 11.3.4 Normalisation

Stations differ greatly in size, from 52,362 riders a year to more than 42 million. As with the bus routes, we divided each hour's average by the station's daily total, so that the 24 values add up to 1.

| Station | Riders per weekday | Share at 08:00 | Share at 17:00 |
|---|---|---|---|
| 86 St (Q) | 16,656 | **16.3%** | 8.9% |
| 47-50 Sts-Rockefeller Ctr | 38,024 | 0.9% | **22.1%** |

Among the 50 busiest stations, these two have the highest share at 08:00 and at 17:00. Riders are counted where they enter, so one station is mostly a starting point in the morning and the other in the evening. The raw totals hide this. The table is the input for the clustering in question Q8.

### 11.3.5 Output

The tables are saved as Parquet files, like the bus tables, and described in the [data dictionary](../documentation/data_dictionary.md). They are the input for the SQL database.
