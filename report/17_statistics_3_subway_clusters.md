# 17. Statistical Findings

## 17.3 Subway demand and daily patterns

As in section 17.1, the data covers all recorded riders in 2023 and not a sample. We report the size of differences and do not use significance tests. The figures come from `python/subway_statistics.py`, `python/eda_subway_demand.py` and `python/cluster_patterns.py`.

### 17.3.1 Daily demand

| Day type | Days | Mean riders | Median | Standard deviation | Variation (SD ÷ mean) |
|---|---|---|---|---|---|
| Weekday | 249 | 3,616,778 | 3,629,773 | 320,904 | 8.9% |
| Weekend | 105 | 2,093,198 | 2,051,238 | 302,932 | 14.5% |
| Holiday | 11 | 2,167,307 | 1,941,879 | 643,179 | 29.7% |

The two tram stations are left out, so that the subway can be compared with the buses.

- **Subway and bus demand are about equally predictable.** Weekday variation is 8.9% for the subway and 8.6% for buses.
- **Holidays vary most**, from 1,269,912 riders on Christmas Day to 3,597,669 on the busiest holiday.
- The quietest ordinary weekday was 24 November, the day after Thanksgiving, with 2,449,080 riders.

### 17.3.2 What explains the variation between weekdays?

| Grouping | Subway | Bus |
|---|---|---|
| Month | 29% | 43% |
| Day of the week | 29% | 13% |

For buses, the time of year matters most. For the subway, the **day of the week matters just as much**. Mondays (3,374,796 riders) and Fridays (3,423,498) are clearly quieter than Wednesdays (3,772,372). Monday is 11% below Wednesday.

### 17.3.3 Demand is uneven between stations

| Measure | Bus routes | Stations |
|---|---|---|
| Top ten, share of riders | 13% | 18% |
| Number that carry half of all riders | 63 of 347 | 63 of 428 |
| Quieter half, share of riders | 12% | 16% |

The median station-hour with riders has 122 of them, while the highest has 20,055. An average would describe neither the large stations nor the small ones, so we compare stations by shares and medians.

### 17.3.4 How good are the clusters?

| Measure | Bus routes | Stations |
|---|---|---|
| Clusters | 2 | 3 |
| Variation between places explained by the clusters | 52% | 71% |
| Average silhouette | 0.59 | 0.36 |
| Places closer to another cluster | 5 of 313 | 9 of 426 |

The bus clusters are better separated on average, but not equally tight. The All-day group scores 0.66 and the Peak-only group only 0.30, and all 5 misplaced routes are in the Peak-only group. The station clusters explain more of the variation, but their borders are less sharp.

### 17.3.5 Are the clusters stable?

We changed the conditions and checked whether places stayed in the same cluster.

| Test | Bus routes | Stations |
|---|---|---|
| Ten other random starting points, lowest agreement (1 is identical) | 0.98 | 1.00 |
| January to June against July to December, same cluster | 99.4% | 96.5% |

The clusters do not depend on chance or on one half of the year. We also changed the minimum number of weekday riders:

| Minimum | Bus routes kept | Peak-only routes left | Best number for buses (elbow, silhouette) | Best number for stations (elbow, silhouette) |
|---|---|---|---|---|
| 100 | 334 | 57 | 2, 3 | 3, 2 |
| **250 (used)** | **313** | **57** | **2, 2** | **3, 2** |
| 500 | 279 | 32 | 2, 2 | 3, 2 |
| 1,000 | 241 | 8 | 3, 3 | 3, 2 |

- **Stations:** the result is the same at every minimum. At most 3 stations change cluster.
- **Buses, 100 to 500:** the two groups hold, and at most 5 routes change cluster. At 100, the silhouette is slightly higher for three clusters (0.603 against 0.599), but the third contains only two very small routes.
- **Buses, 1,000:** the two groups **no longer appear**, and the silhouette for two clusters falls to 0.21. Peak-only routes are small, with a median of 648 riders per weekday, so only 8 of the 57 remain. A high minimum removes the very group we want to describe.

### 17.3.6 A check with data that was not used

K-means used weekday hours only. If the groups are real, they should also differ in ways it never saw.

| Cluster | Median weekend riders, compared with a weekday |
|---|---|
| Bus, All-day | 53% |
| Bus, Peak-only | 0.3% |
| Station, Morning | 49% |
| Station, Two-peak | 60% |
| Station, Evening | 61% |

For buses, the difference is very large, mainly because Peak-only routes rarely run at weekends (section 16.3.7). For stations, only the Morning group stands out, and by less. Weekend figures are riders divided by all weekend days, so closures at weekends may lower them at some stations.

### 17.3.7 Limits

- K-means always produces groups, even when places differ gradually, as stations do. The names describe the average pattern and not every member.
- The cluster names come from the hours in the data. Reasons such as commuting are our interpretation.
- One year cannot show whether the patterns repeat.
