# 16. Exploratory Data Analysis

## 16.1 Bus demand and speed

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
