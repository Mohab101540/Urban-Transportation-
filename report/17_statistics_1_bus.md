# 17. Statistical Findings

## 17.1 Bus demand and speed

The figures come from `python/bus_statistics.py`. They describe all recorded bus riders and trips in 2023, not a sample of them. We therefore report **the size of differences** and do not use significance tests, which are designed for samples.

### 17.1.1 Daily demand

| Day type | Days | Mean riders | Median | Standard deviation | Variation (SD ÷ mean) |
|---|---|---|---|---|---|
| Weekday | 249 | 1,277,606 | 1,290,014 | 110,508 | 8.6% |
| Weekend | 105 | 685,842 | 665,572 | 101,793 | 14.8% |
| Holiday | 11 | 752,431 | 710,860 | 244,848 | 32.5% |

- **Weekdays are predictable.** Demand usually stays within about 9% of the average.
- **Holidays are not.** They range from 358,336 riders on Christmas Day to 1,173,932 on the busiest holiday, so an average holiday is not a useful guide for planning.

### 17.1.2 What explains the variation between weekdays?

We measured how much of the variation in weekday demand lies between groups (eta squared, from 0% to 100%):

| Grouping | Share of variation |
|---|---|
| Month | 43% |
| Day of the week | 13% |

The time of year matters more than the day of the week. Wednesday is the busiest weekday on average (1,314,998 riders) and Friday the quietest (1,211,214), a difference of 8%.

### 17.1.3 Speed by route type

Average weekday speed of each segment, for segments with at least 250 trips:

| Route type | Segments | Slowest quarter is below | Median | Fastest quarter is above |
|---|---|---|---|---|
| Local | 2,770 | 6.0 mph | 7.2 mph | 9.1 mph |
| Select Bus Service (SBS) | 130 | 6.3 mph | 8.1 mph | 11.7 mph |
| Limited | 505 | 6.6 mph | 8.5 mph | 11.1 mph |
| Express | 919 | 7.1 mph | 10.6 mph | 14.7 mph |

Express segments vary the most, because the same routes use both highways and crowded Manhattan streets.

### 17.1.4 Speed lost at peak times

![Distribution of speed lost at peak](../outputs/eda/bus_speed_loss_distribution.png)

For each of 2,991 segments, we compared peak speed with the same segment's late-evening speed:

- The median segment loses **24%** of its speed.
- Half of all segments lose between 18% and 31%.
- One in ten loses more than 37%.

The values are spread evenly around the middle, so the overall loss of about a quarter is typical and is not caused by a few extreme streets.

### 17.1.5 Morning against afternoon

For 2,785 segments with enough trips in both peaks:

| | Morning peak | Afternoon peak |
|---|---|---|
| Median speed lost | 19.7% | 26.3% |

**77% of segments lose more speed in the afternoon.** The median difference is 6.2 percentage points.

### 17.1.6 Is the pattern stable?

We calculated the loss separately for January to June and July to December. The medians were almost equal (24.6% and 24.4%), and the segments ranked in nearly the same order (rank correlation 0.95). The slow segments are therefore slow throughout the year and not because of a short disruption.

### 17.1.7 Limits

- One year cannot show whether the seasonal pattern repeats.
- Slow buses are not proof of heavy traffic, because boarding passengers also slow them down.
- Segments without enough late-evening buses could not be measured.
