# 16. Exploratory Data Analysis

## 16.3 Busiest routes and stations

This section answers Q3: which routes and stations carry the most people? The ranking uses all riders in 2023, including weekends and holidays. It is produced by `python/eda_busiest.py`.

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
