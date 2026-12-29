# 16. Exploratory Data Analysis

## 16.1 Demand by hour and month, and bus speed

### 16.1.1 When does bus demand peak?

![Average bus riders by hour and day](../outputs/eda/bus_hour_by_day.png)

Weekday bus demand has two peaks with different shapes. The morning peak is short: the two hours from 07:00 carry 18% of weekday riders, and Wednesday at 07:00 is the busiest hour of the week, with about 129,000 riders. The afternoon peak is spread over five hours, from 14:00 to 18:59, and carries 36%. Together, these seven hours carry 55% of weekday riders.

Weekends look different. An average weekend day has 685,842 riders, 54% of the weekday average of 1,277,606. There is no morning peak, and demand rises gradually until the middle of the afternoon.

### 16.1.2 How does demand change through the year?

![Average bus riders per day by month](../outputs/eda/bus_month_by_day_type.png)

Weekday demand is highest in May, at 1,386,425 riders per day. It drops to 1,193,264 in August and to 1,126,292 in December, 19% below May. Weekend demand follows a different pattern. It stays high through the summer and reaches its maximum in June.

A fall on weekdays but not at weekends would fit school and work holidays. The data has no information on why people travel, so we cannot confirm this explanation.

### 16.1.3 Unusual days

We compared each day with the usual level for its day of the week. Fourteen days were more than 25% below it, and none was more than 25% above.

| Type of day | Days |
|---|---|
| Federal holidays | 8 |
| The day after Thanksgiving, and 26 to 28 December | 4 |
| 1 January, a Sunday | 1 |
| 4 February, a Saturday | 1 |

We kept these days because the low demand is real. Federal holidays are reported separately, so they do not lower the weekday averages.

### 16.1.4 How does speed change through the day?

![Average weekday bus speed by hour](../outputs/eda/bus_speed_by_hour.png)

| Route type | Slowest hour | Speed | Fastest hour | Speed |
|---|---|---|---|---|
| Local | 15:00 | 6.3 mph | 03:00 | 12.1 mph |
| Select Bus Service (SBS) | 15:00 | 7.7 mph | 03:00 | 13.3 mph |
| Express | 10:00 | 11.7 mph | 02:00 | 18.1 mph |

Local buses take almost twice as long to cover a mile at 15:00 as at 03:00. Demand is highest at 07:00, eight hours before speed reaches its lowest point, so the number of riders alone does not explain when buses are slow.

The express figures need more care, because express buses serve different streets at different hours. Part of the change in their average speed may come from that. Section 15.1 avoids the problem by comparing each segment with itself.

### 16.1.5 Does the subway peak at the same time as buses?

![Share of weekday riders by hour, bus and subway](../outputs/eda/bus_subway_hourly_share.png)

The subway carries 2.8 times as many weekday riders as buses. To compare their patterns, we used each hour's share of the mode's own weekday riders.

| Measure | Bus | Subway |
|---|---|---|
| Riders on an average weekday | 1,277,606 | 3,616,778 |
| Riders on an average weekend day, compared with a weekday | 54% | 58% |
| Busiest hour on weekdays | 07:00 (9.7% of riders) | 17:00 (10.0% of riders) |
| Busiest hour of the week | Wednesday 07:00, about 129,000 | Tuesday 17:00, about 389,000 |
| Share of riders, 07:00 to 08:59 | 18% | 17% |
| Share of riders, 14:00 to 18:59 | 36% | 39% |

In the morning, the subway peaks at 08:00, an hour later than buses. In the afternoon, both peak at 17:00, but for the subway this is the busiest hour of the whole day.

By the rule in section 11.1.5, 14:00 is a peak hour for buses but not for the subway. We use the bus definition for both modes, because buses are the main subject of the project.

The subway figures are citywide totals averaged over days. An average of the station rows would give riders per station and would leave out hours for which a station has no data. The two tram stations, with 2,943,565 riders, are not included.

### 16.1.6 Do the seasons affect both modes equally?

![Weekday riders by month, bus and subway](../outputs/eda/bus_subway_month_index.png)

The chart compares each month with the same mode's average month, which is set to 100. Both modes fall in summer. August is the subway's lowest month, with 3,328,645 weekday riders, 14% below its highest month, October.

The two modes separate at the end of the year. In December, bus demand is 12% below its average month, while subway demand is 1% above. The data does not explain the difference, and one year cannot show whether it repeats.

Thirteen subway days were more than 25% away from the usual level for their day of the week. Eight were federal holidays. Two of the others did not stand out in the bus data: Friday 29 September, 29% below the usual level, and Saturday 9 December, 25% above it.
