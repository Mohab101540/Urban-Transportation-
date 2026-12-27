# 17. Statistical Findings

## 17.2 Express load, and traffic with bus speed

The figures come from `python/run_q6_q7.py` and `python/traffic_and_speed.py`. The load data covers the measured trips of 26 weeks. The traffic data is a small sample of streets, so its results describe the counted sites only. We do not use significance tests. The hours of one site depend on each other, and so do two counters on the same street, so such a test would look more certain than it is.

### 17.2.1 How full are express routes?

| Weekday load of 158 route directions | Lowest tenth is below | Lowest quarter is below | Median | Highest quarter is above | Highest tenth is above |
|---|---|---|---|---|---|
| Average of all hours | 21% | 27% | 33% | 42% | 48% |
| In the fullest hour | 29% | 37% | 47% | 55% | 62% |

The average over all trips is 36.3% (section 11.2). Half of the route directions never pass 47%, even in their fullest hour.

| Load in the fullest hour | Route directions |
|---|---|
| At least 50% | 60 of 158 |
| At least 60% | 22 |
| At least 70% | 5 |
| At least 80% | 1 |

We call a load of 70% or more **close to full**. This limit is our own choice, not one from the publisher. It is below 100% because each value is an average of many buses: if the average is 70%, some of them are probably fuller.

Only 1.1% of the measured trips belong to a route, direction, hour and week with an average of 70% or more. The data has no loads of single buses, so we cannot say how many buses were completely full.

### 17.2.2 Is the pattern stable?

We calculated the load of each route direction separately for weeks starting before 1 July and after it. The medians were 33.1% and 33.5%, and the rank correlation was 0.98, where 1 means an identical order. The same routes were therefore full, or empty, in both halves.

### 17.2.3 How strong is the link between traffic and bus speed?

We calculated a rank correlation inside each site. A value of -1 means that every increase in vehicles comes with slower buses.

| | All hours | 07:00 to 19:59 |
|---|---|---|
| Sites | 19 | 20 |
| Median | -0.83 | -0.26 |
| Range | -0.95 to -0.37 | -0.77 to 0.62 |
| Negative | 19 | 15 |
| Stronger than -0.5 | 17 | 6 |
| Above 0.5 | 0 | 2 |

One site has only 15 hours with at least 20 bus trips, so it appears in the daytime column only.

The first column mostly shows the difference between night and day. At night there are fewer vehicles, but also fewer passengers, and both can make buses faster. The second column removes the night and is therefore the fairer test. There, the link is weak and differs between streets.

The size of the effect is also small. In the three daytime hours with the most vehicles, buses are 5.5% slower than in the three with the fewest, as the median of the 20 sites. They are slower at 14 sites and faster at 6.

### 17.2.4 Does the result depend on our choices?

| Daytime test | Sites | Median | Negative |
|---|---|---|---|
| **Used: 07:00 to 19:59** | **20** | **-0.26** | **15** |
| 06:00 to 21:59 | 19 | -0.48 | 14 |
| 09:00 to 18:59 | 20 | -0.29 | 14 |
| Only sites with two or more counted days | 16 | -0.26 | 12 |
| Only counters within 30 metres of the line | 16 | -0.29 | 13 |

The choice of hours matters most. A longer day includes the quieter early morning and late evening, and the link becomes stronger, as it does over 24 hours. In every version, the sign still differs between streets. The minimum of 20 bus trips per hour has no effect here, because every daytime hour has at least 55.

### 17.2.5 Limits

- **The sample is small.** It has 20 sites, and 4 of them were counted on a single weekday. None is in Queens or Staten Island. The result does not describe New York City.
- **The number of vehicles is not congestion.** In a traffic jam, few vehicles pass a counter although the street is full. This may be one reason why the daytime link is weak.
- **The two sources do not measure the same place or day.** A counter stands on one block, while a bus segment can be longer than a mile. The counts come from a few days, while the speeds are averages of a month.
- **The sites are not independent.** Five of the 20 are on Flatbush Avenue, and two of these share the same bus segment.
- A link does not show a cause. Passengers, traffic lights and parked vehicles also slow buses, and our data does not measure them.
