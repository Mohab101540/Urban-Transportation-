# 10. Data Cleaning and Preprocessing

## 10.1 Bus ridership and speeds

This section covers the two bus datasets, ridership (S1) and speeds (S2). The cleaning is done by `python/clean_bus.py`.

### 10.1.1 Principles

- **Flag before deleting.** A row is removed only if it carries no information or describes something that did not happen. Doubtful rows stay in the data with a label.
- **Do not invent values.** No missing value was replaced with an average.
- **Record every change.** The script logs each rule, the number of rows affected and the reason.
- **Prove that nothing was lost.** Totals are compared before and after, and the script stops if they differ.

### 10.1.2 Summary

| | Rows before | Rows after | Columns before | Columns after |
|---|---|---|---|---|
| Bus ridership | 3,723,000 | 3,039,373 | 4 | 6 |
| Bus speeds | 5,809,047 | 5,654,531 | 22 | 12 |

Ridership has 18% fewer rows, but **the number of riders did not change**. Every removed row had zero riders. Speeds have fewer rows because split records were combined, and the number of bus trips did not change either.

### 10.1.3 Inconsistent route codes

Four routes are written `Q06` to `Q09` in the ridership data and `Q6` to `Q9` in the speed data. Without a correction, a join would silently drop them.

We removed the extra zero, which affected 35,040 rows. The share of riders on routes that match the speed data rose from 98.6% to 99.998%. We also checked that no corrected code clashes with an existing route.

One route with riders, `BX18`, still has no match. It had 6,642 riders, all in January. Its borough and route type are recorded as "Unknown".

### 10.1.4 Zeros that are not real

The ridership data has a row for every route and every hour, even when no bus runs. As a result, 1,465,361 rows (39%) show zero riders. Treating them all as "nobody travelled" would make demand look lower than it was.

We used the bus trips in the speed data to explain each zero:

| Case | Rows | Decision |
|---|---|---|
| The route code had no riders all year (78 codes) | 683,280 | Removed |
| 02:00 on 12 March, skipped when clocks moved forward | 347 | Removed |
| Buses ran, but nobody boarded | 77,965 | Kept as `no_riders`, a true zero |
| No bus trips recorded | 703,769 | Kept as `no_service_seen`, probably filler |

Another 27,650 rows have riders but no recorded bus trips. The riders are real, so these rows were kept and labelled `riders_without_speed_data`.

### 10.1.5 Records split into parts

In the speed data, one segment and hour is sometimes spread over two or more rows. These look like duplicates, and deleting them would be the obvious step. We tested that first.

Of 91,992 groups that differ only in road distance, just 2 have identical travel times and trip counts. They are therefore **parts of the same hour, not copies**. Deleting them would have lost real bus trips.

Combining them removed 154,516 rows and kept every trip. Section 11.1.2 explains the calculation.

### 10.1.6 Missing values

Two stops, `992049` and `992055`, have no name or coordinates. This affects 2,192 rows on routes `Q37` and `Q60`. The values are not missing at random: they are absent in every row for these stops, so nothing in the data could be used to estimate them.

Both stops are flagged and left off maps. The two `Q60` segments that use stop `992055` also show the same speed in every row. Real speeds vary, so these are probably filler values, and both segments are left out of the speed queries.

### 10.1.7 Unreliable and conflicting values

- **Few bus trips.** 596,895 combined rows rest on fewer than 5 trips. They are 11% of the rows but only 2.5% of the trips, so weighting by trips limits their effect. They are flagged.
- **Published speed.** In 1,206 combined rows, the published speed differs by more than 1% from distance divided by time. We recalculated the speed for every row, so that one definition applies throughout.
- **Timestamp.** The published timestamp disagrees with the day of the week in 86% of rows. We dropped it and kept the month, day of the week and hour.

### 10.1.8 Outliers

The course covers two standard rules for finding outliers: the z-score and the interquartile range (IQR). We tested both, along with a rule of our own that flags a speed more than 3 times above or below **the same segment's median**.

| Rule | Rows flagged | Of these, on segments that are normally fast | Unusually slow speeds found |
|---|---|---|---|
| Z-score above 3 | 83,999 | 85% | 0 |
| IQR, 1.5 times | 210,186 | 59% | 0 |
| IQR, 3 times | 48,562 | 94% | 0 |
| **3 times from the segment's median (chosen)** | **4,021** | **13%** | **2,679** |

The standard rules compare every segment with the whole city. They mostly flag fast roads, which are not errors, and they find no unusually slow buses. Our rule compares each segment with itself, so it finds unusual speeds in both directions.

The 4,021 rows were **flagged and kept**, because a very slow bus may be real. Removing them would change the average speed in any hour by at most 0.07 mph, so the results do not depend on this choice.

### 10.1.9 Validation

All 13 automatic checks passed. The main ones are:

| Check | Before | After |
|---|---|---|
| Bus riders | 398,414,042 | 398,414,042 |
| Transfers | 73,495,567 | 73,495,567 |
| Bus trips | 84,995,552 | 84,995,552 |
| Riders after joining to speeds | 398,414,042 | 398,414,042 |
| Repeated keys in either table | - | 0 |

Seven further tests check the cleaning rules on small examples with known answers. Running the full process twice produced identical files.

### 10.1.10 Remaining limitations

- "No service" is inferred from the speed data. It is not based on a timetable.
- Published speeds never exceed 40 mph, which suggests that the publisher limits them. Speeds on highways may be understated.
- Clocks moved back on 5 November, so 01:00 happened twice. The data has one row for that hour, and we left it unchanged.
