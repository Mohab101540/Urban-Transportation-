# Phase 3: bus ridership and speeds

Owner: Mohab. Sources: S1 and S2. Scripts: `python/clean_bus.py` and `python/eda_bus.py`.

Numbers come from [bus_quality.json](../outputs/cleaning/bus_quality.json) and [bus_results.json](../outputs/eda/bus_results.json).

## 1. Before and after

| | Rows before | Rows after | Columns before | Columns after |
|---|---|---|---|---|
| Bus ridership | 3,723,000 | 3,039,373 | 4 | 6 |
| Bus speeds | 5,809,047 | 5,654,531 | 22 | 12 |

**No riders and no bus trips were lost.** The script compares totals before and after (398,414,042 riders) and stops if they differ. All 13 checks passed.

## 2. What was changed

| Problem | Rows | Action | Why |
|---|---|---|---|
| Codes `Q06` to `Q09` | 35,040 | Renamed `Q6` to `Q9` | The speed table writes them that way |
| 78 route codes with no riders all year | 683,280 | Removed, [listed here](../outputs/cleaning/bus_unused_routes.csv) | They carry no information |
| 02:00 on 12 March | 347 | Removed | Clocks moved forward, so this hour did not exist |
| Zero riders, buses recorded | 77,965 | Kept, `no_riders` | A true zero |
| Zero riders, no buses recorded | 703,769 | Kept, `no_service_seen` | Probably filler |
| Riders, no buses recorded | 27,650 | Kept, `riders_without_speed_data` | The riders are real |
| One segment-hour split over rows | 154,516 | Combined, weighted by trips | They are parts of one hour, not copies |
| Published speed is not distance / time | 1,206 | Flagged, speed recalculated | One definition everywhere |
| Speed from fewer than 5 trips | 596,895 | Flagged | Weak evidence |
| Speed outliers | 4,021 | Flagged and kept | Unusual but possible |
| Stops with no name or location | 2 | Flagged | Not available in the source |
| The same speed in every row, on the two `Q60` segments that touch those stops | 2,072 | Kept, left out of the Q4 and Q5 queries | Real speeds vary, so these are probably filler |

### Missing values

We did not fill anything with an average. The two stops without coordinates are missing in every row, so there is nothing to estimate them from. They are left off maps and out of the Q4 and Q5 queries.

### Outliers

Lecture 8 teaches the z-score and IQR rules. We tested both against our own rule on all 5.65 million speeds:

| Rule | Rows flagged | Share on roads that are normally fast | Unusually slow rows found |
|---|---|---|---|
| Z-score, 3 standard deviations | 83,999 | 85% | 0 |
| IQR, 1.5 | 210,186 | 59% | 0 |
| IQR, 3 | 48,562 | 94% | 0 |
| **Ours: 3 times from the segment's own median** | **4,021** | **13%** | **2,679** |

The standard rules compare a highway with a city street, so most of what they flag is just fast roads, and they miss every unusually slow bus. Ours compares each segment with itself. Removing our outliers would change the hourly averages by at most 0.07 mph, so keeping them is safe.

Published speeds never exceed 40 mph, which suggests that the publisher caps or filters them. Highway speeds may therefore be understated.

## 3. Transformations

- **Aggregation:** ridership and speed are joined in `bus_route_profile` by route, month, day of week and hour. Total riders are unchanged by the join.
- **Normalisation:** `bus_hourly_share` turns each route's hours into shares of its weekday riders, so big and small routes can be compared by pattern.
- **Encoding:** days become 1 to 7 and hours are grouped into ordered time periods. Readable labels are kept as well.

## 4. What the data shows

Bus side only. The subway side uses Vincent's cleaned data and is in [section 16 of the detailed notes](../report_details/16_eda_1_bus.md).

### Q1: when does demand peak?

![Average riders by hour and day](../outputs/eda/bus_hour_by_day.png)

- The busiest slot is **Wednesday at 07:00**, with about 129,000 riders in the hour.
- Seven peak hours (07:00-08:59 and 14:00-18:59) carry **55% of weekday riders**.
- An average weekday has 1,277,606 riders, a weekend day 685,842 and a federal holiday 752,431.

### Q2: how does demand change through the year?

![Average riders per day by month](../outputs/eda/bus_month_by_day_type.png)

- Weekday demand is highest in **May** (1,386,425 a day) and lowest in **December** (1,126,292), a fall of 19%.
- August is also low (1,193,264). Weekend demand does not fall in the same way.
- 14 days were more than 25% away from normal for their weekday, all of them below it. Eight were federal holidays and four were the days after Thanksgiving and Christmas. They are kept and [listed here](../outputs/eda/bus_unusual_days.csv).
- School holidays may explain the summer and December falls, but this data cannot prove it. One year also cannot show whether the pattern repeats.

### Bus speed through the day

![Average weekday speed by hour](../outputs/eda/bus_speed_by_hour.png)

- Local buses are slowest at **15:00**, averaging 6.3 mph, against 7.0 mph at 08:00.
- Select Bus Service follows the same shape, about 1.4 mph faster at its slowest. Express routes are slowest at 10:00 (11.7 mph).
- These averages mix different streets at different hours. Q5 will compare each segment with itself.

## 5. Limits

- "No service" is inferred from speed data by month, weekday and hour. It is not a timetable.
- Slow buses are not proof of traffic. Boarding passengers also slow buses.
- Route type is the main type only. 114 routes run more than one type, and ridership cannot be split between them.

## 6. Run it

```powershell
.venv\Scripts\python.exe python\clean_bus.py
.venv\Scripts\python.exe python\eda_bus.py
.venv\Scripts\python.exe -m pytest
```

Cleaning takes about a minute. Running it twice gives identical files.
