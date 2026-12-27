# 16. Exploratory Data Analysis

## 16.1 Demand by hour and month, and bus speed

### 16.1.1 When does bus demand peak?

![Average bus riders by hour and day](../outputs/eda/bus_hour_by_day.png)

Weekday demand has two peaks with different shapes:

- **The morning peak is short and sharp.** The busiest hour of the week is Wednesday at 07:00, with about 129,000 riders.
- **The afternoon peak is longer.** It lasts from 14:00 to 18:59 and carries 36% of weekday riders, against 18% in the two morning peak hours.

An average weekday has 1,277,606 riders, and an average weekend day has 685,842, or 54% of that. Weekends have no morning peak: demand rises slowly towards the afternoon.

### 16.1.2 How does demand change through the year?

![Average bus riders per day by month](../outputs/eda/bus_month_by_day_type.png)

- Weekday demand is highest in May, with 1,386,425 riders per day.
- It falls to 1,193,264 in August and 1,126,292 in December. December is 19% below May.
- Weekend demand does not follow the same pattern. It stays high through the summer.

A fall on weekdays but not weekends would fit school and work holidays. The data has no information on why people travel, so it cannot confirm this.

### 16.1.3 Unusual days

Fourteen days were more than 25% below the usual level for their day of the week, and none was more than 25% above it.

| Type of day | Days |
|---|---|
| Federal holidays | 8 |
| The day after Thanksgiving, and 26 to 28 December | 4 |
| 1 January, a Sunday | 1 |
| 4 February, a Saturday | 1 |

These days are real, so they stay in the data. Federal holidays are reported separately, so they do not lower the weekday averages.

### 16.1.4 How does speed change through the day?

![Average weekday bus speed by hour](../outputs/eda/bus_speed_by_hour.png)

| Route type | Slowest hour | Speed | Fastest hour | Speed |
|---|---|---|---|---|
| Local | 15:00 | 6.3 mph | 03:00 | 12.1 mph |
| Select Bus Service (SBS) | 15:00 | 7.7 mph | 03:00 | 13.3 mph |
| Express | 10:00 | 11.7 mph | 02:00 | 18.1 mph |

Local buses take almost twice as long to cover a mile at 15:00 as at 03:00. Their slowest hour is **not** the hour with the most riders: demand is highest at 07:00, but speed is lowest at 15:00.

Express buses follow a different pattern, partly because they serve different streets at different hours. The comparison in section 15.1 avoids this problem by comparing each segment with itself.

### 16.1.5 Does the subway peak at the same time as buses?

![Share of weekday riders by hour, bus and subway](../outputs/eda/bus_subway_hourly_share.png)

The subway carries 2.8 times as many riders, so we compare **shares** of each mode's weekday riders and not totals.

| Measure | Bus | Subway |
|---|---|---|
| Riders on an average weekday | 1,277,606 | 3,616,778 |
| Riders on an average weekend day, compared with a weekday | 54% | 58% |
| Busiest hour on weekdays | 07:00 (9.7% of riders) | 17:00 (10.0% of riders) |
| Busiest hour of the week | Wednesday 07:00, about 129,000 | Tuesday 17:00, about 389,000 |
| Share of riders, 07:00 to 08:59 | 18% | 17% |
| Share of riders, 14:00 to 18:59 | 36% | 39% |

- **The morning peak comes an hour later on the subway**, at 08:00 instead of 07:00.
- **The afternoon matters more on the subway.** Both modes have their afternoon peak at 17:00, but for the subway it is the busiest hour of the day.
- By our peak rule, 14:00 is a peak hour for buses but not for the subway. The project keeps the bus definition for both, because buses are its centre.

Subway hours are citywide totals averaged over days. Averaging the station rows would give riders per station and would ignore hours in which a station has no data. The figures leave out the two tram stations, which had 2,943,565 riders.

### 16.1.6 Do the seasons affect both modes equally?

![Weekday riders by month, bus and subway](../outputs/eda/bus_subway_month_index.png)

Each month is compared with the same mode's average month, which is set to 100.

- **Both fall in summer.** August is the subway's lowest month, with 3,328,645 weekday riders. That is 14% below October, its highest month.
- **They separate at the end of the year.** In December, bus demand is 12% below its average month, while subway demand is 1% above.

One year cannot show whether this repeats, and the data does not explain it.

Thirteen subway days were more than 25% away from the usual level for their day of the week. Eight were federal holidays. Unlike the bus data, they include Friday 29 September (29% below) and Saturday 9 December (25% above).
