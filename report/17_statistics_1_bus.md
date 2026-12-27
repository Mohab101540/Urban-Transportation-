# 17. Statistical Findings

## 17.1 Bus demand and speed

The script `python/bus_statistics.py` calculates the figures in this section. They describe all the bus riders and trips recorded in 2023. Significance tests are designed for samples, so we report the size of each difference instead.

### 17.1.1 Daily demand

| Day type | Days | Mean riders | Median | Standard deviation | Variation (SD ÷ mean) |
|---|---|---|---|---|---|
| Weekday | 249 | 1,277,606 | 1,290,014 | 110,508 | 8.6% |
| Weekend | 105 | 685,842 | 665,572 | 101,793 | 14.8% |
| Holiday | 11 | 752,431 | 710,860 | 244,848 | 32.5% |

Weekdays are the most predictable, with a standard deviation of less than 9% of the mean. Holidays vary much more. Christmas Day had 358,336 riders, while the busiest federal holiday had 1,173,932, more than three times as many. An average holiday would therefore be a poor guide for planning service.

### 17.1.2 What explains the variation between weekdays?

We used eta squared to measure how much of the variation in weekday demand lies between groups of days. A value of 0% means that the groups have equal averages, and 100% means that all the variation lies between them.

| Grouping | Share of variation |
|---|---|
| Month | 43% |
| Day of the week | 13% |

The month matters more than the day of the week. Wednesday is the busiest weekday, with 1,314,998 riders on average, about 9% more than Friday, the quietest, with 1,211,214.

### 17.1.3 Speed by route type

This table shows the average weekday speed of each segment with at least 250 trips.

| Route type | Segments | Slowest quarter is below | Median | Fastest quarter is above |
|---|---|---|---|---|
| Local | 2,770 | 6.0 mph | 7.2 mph | 9.1 mph |
| Select Bus Service (SBS) | 130 | 6.3 mph | 8.1 mph | 11.7 mph |
| Limited | 505 | 6.6 mph | 8.5 mph | 11.1 mph |
| Express | 919 | 7.1 mph | 10.6 mph | 14.7 mph |

Express segments are the fastest and also differ most from each other. A likely reason is that express routes combine highways with crowded Manhattan streets, but we did not test this.

### 17.1.4 Speed lost at peak times

![Distribution of speed lost at peak](../outputs/eda/bus_speed_loss_distribution.png)

For 2,991 segments, we compared speed at peak times with the same segment's speed between 21:00 and 23:59. The median segment loses 24%. Half of all segments lose between 18% and 31%, and one in ten loses more than 37%.

The median is close to the overall loss of 25% (section 15.1.5), so a loss of about a quarter is typical and does not come from a few extreme streets. The lost time is less evenly spread. The worst tenth of segments accounts for 31% of all lost bus-hours.

### 17.1.5 Morning against afternoon

We compared the two peaks on the 2,785 segments that have enough trips in both.

| | Morning peak | Afternoon peak |
|---|---|---|
| Median speed lost | 19.7% | 26.3% |

The afternoon loss is larger on 77% of these segments, and the median difference is 6.2 percentage points.

### 17.1.6 Is the pattern stable?

We calculated the loss separately for January to June and for July to December. The medians were almost equal, 24.6% and 24.4%. The segments were also ranked in nearly the same order, with a rank correlation of 0.95, where 1 means an identical order. The segments that lose the most speed are therefore largely the same in both halves of the year, which makes a short disruption an unlikely explanation.

### 17.1.7 Limits

Slow buses are not proof of heavy traffic, because boarding passengers also slow them down. Segments without enough late-evening trips could not be measured, so the results do not cover every street with a bus route. The data also covers one year only, so we cannot say whether the monthly pattern repeats.
