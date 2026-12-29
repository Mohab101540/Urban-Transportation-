# 16. Exploratory Data Analysis

## 16.3 Busiest places and daily patterns

The first part of this section answers Q3: which routes and stations carry the most people? The ranking uses all riders in 2023, including weekends and holidays. It is produced by `python/eda_busiest.py`.

### 16.3.1 The busiest bus routes

![The ten busiest bus routes](../outputs/eda/q3_busiest_routes.png)

- `Q58` in Queens is first, with 6.6 million riders. `M15+` in Manhattan is close behind, with 6.5 million.
- **The order depends on the day.** `M15+` is the busiest route on weekdays (20,518 riders a day, against 20,405 on `Q58`). `Q58` is ahead at weekends.
- Five of the ten routes are in Queens, which carries 32% of all bus riders, more than any other borough.
- `Q44+` has the borough "Other". This is the publisher's own label, and we kept it.

**Two codes can share one route number.** Select Bus Service has its own code, so `M15+` and the ordinary `M15` are ranked separately. Added together they carry 10.5 million riders, far more than `Q58`. We rank the codes as published, because the publisher reports the two services separately, and Select Bus Service is faster (section 16.1.4).

### 16.3.2 The busiest stations

![The ten busiest stations](../outputs/eda/q3_busiest_stations.png)

- Times Sq-42 St is first, with 42.7 million riders. Grand Central-42 St follows with 30.2 million.
- Eight of the ten are in Manhattan. The other two, Jackson Hts-Roosevelt Av and Flushing-Main St, are in Queens.
- The same ten stations lead on weekdays and at weekends, but not equally. Times Sq keeps 68% of its weekday riders at weekends, and Grand Central only 48%.

**The ranking depends on what counts as one station.** The source treats 34 St-Penn Station as two stations, one for the A, C and E and one for the 1, 2 and 3. Together they have 31.8 million riders, which would put Penn Station second, ahead of Grand Central. We kept the publisher's definition, because each complex has its own ID and location.

### 16.3.3 Where the stations are

![Map of stations by riders](../outputs/eda/q3_station_map.png)

| Borough | Stations with data | Share of stations | Share of riders |
|---|---|---|---|
| Manhattan | 123 | 29% | **55%** |
| Brooklyn | 156 | 36% | 22% |
| Queens | 79 | 18% | 15% |
| Bronx | 68 | 16% | 7% |
| Staten Island | 2 | 0.5% | 0.2% |

Riders are counted where they **enter**. Someone who travels from Brooklyn to Manhattan and back is counted once in each borough, so the map shows where journeys start and not where people live.

Staten Island is not comparable, because 19 of its 21 stations have no data. The two tram stations are included and rank 212th and 229th.

### 16.3.4 Is demand concentrated in a few places?

| | Bus routes | Stations |
|---|---|---|
| Number | 347 | 428 |
| Share of riders in the top ten | 13% | 18% |
| Number that carry half of all riders | 63 (18%) | 63 (15%) |
| Share of riders in the quieter half | 12% | 16% |

Both networks are concentrated: **fewer than one in five routes or stations carries half of the riders.** The difference is where they are. Of the 63 leading stations, 46 are in Manhattan. The 63 leading bus routes are spread out, with 19 in Brooklyn and 18 each in Queens and Manhattan.

Buses and the subway therefore have different centres. The subway gathers its riders in central Manhattan, while Queens and Brooklyn together carry 58% of bus riders.

### 16.3.5 What kinds of daily pattern exist?

Q8 asks whether routes and stations share a few typical days. We used K-means clustering, which puts places with similar patterns into the same group. Each place is described by **the share of its weekday riders in each of the 24 hours**, so a small station and a large one can be in the same group. Buses and stations were clustered separately, because a bus count includes both directions of a journey on one route, while a station counts only the people entering there.

Places with fewer than 250 riders per weekday, about 10 an hour, were left out. A few people can change the shape of their day. This removed 34 of 347 bus routes and 2 of 428 stations, with only 0.28% of weekday bus riders and 0.01% of weekday subway riders.

### 16.3.6 How many groups?

![Elbow and silhouette for one to eight clusters](../outputs/eda/q8_choose_k.png)

We tested one to eight clusters with two methods. The **elbow** shows where extra clusters stop explaining much more. The **silhouette** measures how much closer each place is to its own group than to the next one, from -1 to 1.

| | Elbow | Silhouette | Chosen |
|---|---|---|---|
| Bus routes | 2 | 2 (score 0.59) | **2** |
| Stations | 3 | 2 (0.50, against 0.36 for 3) | **3** |

- **Buses:** both methods agree, and the score falls to 0.22 with three clusters.
- **Stations:** the methods disagree, and the elbow prefers 3 only narrowly. We chose 3 because the third cluster cuts the unexplained variation from 42% to 29%, and because the elbow picks 3 at every minimum we tested (section 17.3.5). The lower score means that stations change **gradually** from one type to the next, so stations near the border could belong to either.

### 16.3.7 Bus routes: all day or peak only

![Daily pattern of the two bus clusters](../outputs/eda/q8_bus_patterns.png)

| Cluster | Routes | Weekday riders | Riders, 10:00 to 14:59 | Weekend riders, compared with a weekday (median) |
|---|---|---|---|---|
| All-day | 256 | 97% | 25% | 53% |
| Peak-only | 57 | 3% | 3% | 0.3% |

- **Peak-only** routes carry 95% of their riders between 05:00 and 09:59 or between 15:00 and 19:59. 45 of the 57 are express routes.
- Not every express route is like this: 18 of 63 have an all-day pattern.
- More than half of the Peak-only routes (30) are in Staten Island.

**This pattern mostly shows when the buses run.** Using the speed data, as in section 10.1.4, we counted the hours in which no bus was recorded:

| Cluster | Weekdays, 10:00 to 14:59 | Weekends, 05:00 to 22:59 |
|---|---|---|
| All-day | 0.2% | 5% |
| Peak-only | **67%** | **88%** |

Few midday riders on these routes therefore does not mean that nobody wanted to travel. In most of those hours there was probably no bus to take.

### 16.3.8 Stations: morning, evening or both

![Daily pattern of the three station clusters](../outputs/eda/q8_station_patterns.png)

| Cluster | Stations | Weekday riders | Riders, 05:00 to 09:59 | Riders, 15:00 to 19:59 | Busiest hour |
|---|---|---|---|---|---|
| Morning | 187 | 23% | **49%** | 22% | 07:00 |
| Two-peak | 138 | 32% | 35% | 32% | 08:00 |
| Evening | 101 | 45% | 15% | **49%** | 17:00 |

![Map of station clusters](../outputs/eda/q8_station_map.png)

- **Evening stations are in the centre.** 80 of the 101 are in Manhattan. They are fewer but larger, and carry 45% of weekday riders.
- **Morning stations surround it.** 175 of the 187 are in the Bronx, Brooklyn and Queens.
- Riders are counted where they enter. This pattern fits people travelling from the outer boroughs in the morning and returning from Manhattan in the evening, although the data does not record why they travel.
- Times Sq-42 St and both Penn Station complexes are Two-peak, while Grand Central is Evening. Passengers arriving from the bus terminal and long-distance trains may explain the morning peak, but the data cannot confirm this.

### 16.3.9 What this means for planning

A single citywide peak hides these differences. Entrances at Morning stations are under most pressure around 07:00, and at Evening stations around 17:00. Peak-only bus routes carry almost all of their riders in two short periods. The data cannot show whether people would use them at midday, because they rarely run then.
