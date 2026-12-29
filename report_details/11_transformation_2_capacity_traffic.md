# 11. Data Transformation

## 11.2 Express capacity and traffic counts

### 11.2.1 Tables

| Table | Rows | One row is |
|---|---|---|
| `express_load` | 49,336 | One route, direction, week, day type and hour |
| `count_sites` | 150 | One counting site |
| `traffic_counts` | 85,106 | One site, recorder and 15 minutes |
| `site_stop_links` | 279 | One counting site and one bus stop near it |

The traffic file repeats the street, borough and location in every row. We moved them to `count_sites`, so each is stored once. The borough of an express route was dropped, because `bus_routes` already has it.

### 11.2.2 Calculating load correctly

As with speeds, a simple average is misleading. We weight each load by its measured trips:

> load = sum of (load × trips) ÷ sum of trips

**Example.** Route SIM1C, northbound, on weekdays at 07:00, has data for 14 weeks and 31 trips. In one week, a single bus was measured with a load of 100%.

| Method | Average load |
|---|---|
| Every week counts the same | 48% |
| **Every trip counts the same** | **43%** |

The single full bus pulls the simple average up. For the whole table, the simple average is 29% and the weighted one is 36%. Here the simple average is too low, because rows with few trips tend to have lower loads.

### 11.2.3 Converting locations

The counting sites use the New York State Plane system (EPSG:2263), which measures in feet. Maps and Tableau need latitude and longitude, so we converted them with the pyproj library.

We checked the result on a map. The grey dots are bus stops, which come from a different source.

![Counting sites on the bus stop map](../outputs/eda/traffic_sites_map.png)

All 150 sites land on the city, and the sites of each borough are grouped where that borough is. A wrong conversion would have placed them in the sea or in another state.

### 11.2.4 Linking counting sites to bus stops

The two datasets share no code, so we joined them by distance. Each site is linked to every bus stop within 250 metres. This gave 279 links for 76 of the 150 sites.

The bus data lists only timepoint stops, where buses are timed, so many ordinary stops are not included. A link means only that a stop is **near**. It may be on another street or serve the other direction. The links describe what is around a counter, but they are not enough for question Q9. There we match counters with bus segments by street, direction and position (section 16.2.5).

### 11.2.5 Encoding and new features

| Feature | Created from | Why |
|---|---|---|
| `direction` as N, S, E, W | NB, SB, EB, WB | Matches the bus speed data |
| `site_id`, such as `41425-N` | Segment and direction | The two directions are separate sites |
| `series`, 1 or 2 | Order of the file | Separates two recorders at one site |
| `is_low_sample` | Measured trips | Marks weak evidence |
| `is_complete_day`, `is_all_zero_day` | Intervals and volumes per day | Select days that can be compared |
