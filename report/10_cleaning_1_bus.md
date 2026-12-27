# 10. Data Cleaning and Preprocessing

## 10.1 Bus ridership and speeds

The script `python/clean_bus.py` cleans the ridership (S1) and speed (S2) data. This section explains each decision and the evidence behind it.

### 10.1.1 Approach

We preferred labelling doubtful rows to deleting them. A row was removed only if it carried no information or described an hour that did not exist. We did not replace missing values with averages, because that would have added numbers nobody measured.

The script records every rule, the number of rows it affected and the reason. It also compares totals before and after cleaning, and it stops if they differ.

### 10.1.2 Summary

| | Rows before | Rows after | Columns before | Columns after |
|---|---|---|---|---|
| Bus ridership | 3,723,000 | 3,039,373 | 4 | 6 |
| Bus speeds | 5,809,047 | 5,654,531 | 22 | 12 |

Ridership lost 18% of its rows but no riders, because every removed row was zero. The speed table is shorter because we combined split records, which kept every bus trip.

### 10.1.3 Inconsistent route codes

If the codes `Q06` to `Q09` had stayed as published, a join to the speed data would have dropped these four routes without any warning. We removed the extra zero in 35,040 rows. The share of riders on routes that match the speed data rose from 98.6% to 99.998%. We also checked that no corrected code clashes with an existing route.

Route `BX18` still has no match. It carried 6,642 riders, all in January. We kept them and recorded the route's borough and type as "Unknown".

### 10.1.4 Interpreting zeros

Counting every zero as an hour when nobody travelled would make demand look lower than it was. The speed data helped us separate the cases, because it shows whether any bus trips were recorded on a route in that month, day of the week and hour.

| Case | Rows | Decision |
|---|---|---|
| The route code had no riders all year (78 codes) | 683,280 | Removed |
| 02:00 on 12 March, skipped when clocks moved forward | 347 | Removed |
| Buses ran, but nobody boarded | 77,965 | Kept as `no_riders`, a true zero |
| No bus trips recorded | 703,769 | Kept as `no_service_seen`, probably filler |

The opposite case also occurs: 27,650 rows have riders but no recorded bus trips. We kept these riders and labelled the rows `riders_without_speed_data`.

### 10.1.5 Records split into parts

The speed data sometimes spreads one segment and hour over two or more rows that differ only in road distance or stop order. The obvious step would be to delete the extra rows as duplicates, so we first tested whether they were.

If they were copies, their travel times and trip counts would be the same. We examined 91,992 groups of rows that differ only in road distance, and just 2 had identical times and trips. Among 62,316 groups that differ only in stop order, 24 did. We concluded that the rows describe different buses in the same hour, and that deleting them would have lost real trips.

We combined them instead, which reduced the table by 154,516 rows. Section 11.1.2 explains how the combined speed is calculated.

### 10.1.6 Missing values

Stops `992049` and `992055`, on routes `Q37` and `Q60`, have no name or coordinates. These values are missing in every row for both stops, so nothing in the dataset could be used to estimate them. We flagged the stops and left them off maps.

The two `Q60` segments with a constant speed (section 9.1.1) both use stop `992055`. We left these segments out of the speed queries, because their speeds are probably not measurements.

### 10.1.7 Unreliable and conflicting values

After combining the split rows, 596,895 rows still rest on fewer than 5 trips. They make up 11% of the rows but only 2.5% of the trips. We flagged them and weighted every average by trips, which limits their influence.

In 1,206 combined rows, the published speed differs from distance divided by time by more than 1%. We recalculated the speed in every row so that the whole table follows one definition.

We dropped the published timestamp because it contradicts the stated day in most rows. The month, day of the week and hour are kept.

### 10.1.8 Outliers

The course covers two standard rules for finding outliers, the z-score and the interquartile range (IQR). We compared both with a rule of our own, which flags a speed more than 3 times above or below the median of the same segment.

| Rule | Rows flagged | Of these, on segments that are normally fast | Unusually slow speeds found |
|---|---|---|---|
| Z-score above 3 | 83,999 | 85% | 0 |
| IQR, 1.5 times | 210,186 | 59% | 0 |
| IQR, 3 times | 48,562 | 94% | 0 |
| **3 times from the segment's median (chosen)** | **4,021** | **13%** | **2,679** |

The standard rules compare every segment with the whole city, so they mainly flag roads where buses are always fast. They also miss unusually slow buses, which matter most in a study of delays. Our rule compares each segment with its own normal speed and finds unusual values in both directions.

We flagged the 4,021 rows and kept them, because a very slow bus can be real. To test this decision, we removed them and recalculated the average speed for each hour. The largest change was 0.07 mph, too small to affect the results.

### 10.1.9 Validation

All 13 automatic checks passed. The table shows the most important ones.

| Check | Before | After |
|---|---|---|
| Bus riders | 398,414,042 | 398,414,042 |
| Transfers | 73,495,567 | 73,495,567 |
| Bus trips | 84,995,552 | 84,995,552 |
| Riders after joining to speeds | 398,414,042 | 398,414,042 |
| Repeated keys in either table | - | 0 |

Seven tests also check the cleaning rules on small examples with known answers. Running the full process twice produced identical files.

### 10.1.10 Remaining limitations

We infer "no service" from missing bus trips, because we have no timetable to confirm it. Speeds on highways may be understated if the publisher does limit them at 40 mph. Finally, 01:00 on 5 November happened twice when the clocks moved back, but the data has only one row for that hour. We left it unchanged.
