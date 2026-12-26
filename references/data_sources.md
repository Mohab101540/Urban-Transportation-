# Data sources

All sources were accessed on **27 December 2026**. Column names, row counts and match rates below come from live queries to each portal's API on that date, unless marked otherwise.

## Selected

| # | Dataset | Publisher | ID and link | Period we use |
|---|---|---|---|---|
| S1 | MTA Bus Hourly Ridership: 2020-2024 | Metropolitan Transportation Authority (MTA) | [kv7t-n8in](https://data.ny.gov/d/kv7t-n8in) | 2023 |
| S2 | MTA Bus Route Segment Speeds: 2023 - 2024 | MTA | [58t6-89vi](https://data.ny.gov/d/58t6-89vi) | 2023 |
| S3 | MTA Express Bus Capacity: April 2023 - September 2023 | MTA | [4tpr-3bvc](https://data.ny.gov/d/4tpr-3bvc) | All |
| S4 | MTA Subway Hourly Ridership: 2020-2024 | MTA | [wujg-7c2s](https://data.ny.gov/d/wujg-7c2s) | 2023 |
| S5 | MTA Subway Stations and Complexes | MTA | [5f5g-n3cz](https://data.ny.gov/d/5f5g-n3cz) | Current reference table |
| S6 | Automated Traffic Volume Counts | NYC Department of Transportation | [7ym2-wayt](https://data.cityofnewyork.us/d/7ym2-wayt) | 2023 |

### Terms of use

- **S1 to S5 (data.ny.gov):** [OPEN-NY Terms of Use](https://data.ny.gov/download/77gx-ii52/application/pdf), last modified 8 March 2013. We read this document. Lawful reuse is allowed and attribution is not required. The State gives no warranty of accuracy. We cite the MTA anyway, as the course requires.
- **S6 (NYC Open Data):** the city's [Open Data FAQ](https://www.nyc.gov/opendata/get-started/FAQs) says there are no restrictions on the use of Open Data. The general [NYC.gov terms](https://www.nyc.gov/main/terms-of-use) cover the website, reserve rights in its content and give no warranty. They do not mention Open Data datasets. We rely on the FAQ and cite NYC DOT.
- None of the six datasets has a value in its portal licence field.

## Checks run

| Check | Result | Scope |
|---|---|---|
| S1 to S2 on route ID, as published | 337 of 425 routes, 98.5% of ridership | S1 for 8-14 May 2023, S2 for May 2023 |
| S1 to S2 after fixing `Q06`-`Q09` to `Q6`-`Q9` | 341 routes, 100% of ridership. The remaining routes checked had zero riders | Same |
| S3 to S1 and S2 on route ID | 79 of 79 routes in both | S3 all, S1 and S2 as above |
| S4 to S5 on complex ID | 426 of 428. `TRAM1` and `TRAM2` have no match | S4 for 8-14 May 2023 |
| S6 counting sites near a bus timepoint | 61 of 128 within 250 m, 90 within 400 m | Bus timepoints served on Wednesdays at 08:00, May 2023 |
| S1 full-year coverage | Every month complete for route M15 | One route |
| S4 full-year coverage | Complete for complex 611, except one hour in March (743 of 744) | One station complex |

### Size

| Source | Rows |
|---|---|
| S1 | 1,713,600 in one week at full detail, 71,400 when summed to route and hour |
| S2 | 5,809,047 for 2023 |
| S3 | 49,336 |
| S4 | 491,415 in one week at full detail |
| S5 | 445 |
| S6 | 85,106 for 2023, covering 127 street segments |

Full-table counts for S1 and S4 timed out on the portal, so we do not quote them.

### Data quality results

| Source | Finding | Result | Scope |
|---|---|---|---|
| S1 | Route-hours with zero riders | 27,702 of 71,400 | 8-14 May 2023 |
| S2 | Rows based on under 5 bus trips | 51,223 of 479,057 | May 2023 |
| S2 | Missing coordinates | 98 (stop), 87 (next stop) | May 2023 |
| S2 | Speed range | 0.24 to 39.99 mph | May 2023 |
| S2 | Routes with more than one route type | 114 of 341 | May 2023 |
| S2 | Routes with more than one borough | 0 of 341 | May 2023 |
| S3 | Rows based on under 3 measured trips | 18,956 of 49,336 | All |
| S3 | Rows at the maximum load of 100% | 12 | All |
| S6 | Repeated site, direction and time keys | 4,767, also when `requestid` is included | 2023 |

Chicago row counts on the same date: 1,346,639 rail station-days, 1,131,237 bus route-days, and 10,776,684 traffic records by region.

### Queries to repeat the checks

Send each query to `https://<host>/resource/<id>.json?$query=<query>`.

```sql
-- S1: ridership by route for the test week (data.ny.gov/kv7t-n8in)
SELECT bus_route, count(*) AS n, sum(ridership) AS riders
WHERE transit_timestamp >= '2023-05-08T00:00:00' AND transit_timestamp < '2023-05-15T00:00:00'
GROUP BY bus_route LIMIT 5000

-- S1: route-hour extract, zero rows counted from the result (data.ny.gov/kv7t-n8in)
SELECT transit_timestamp, bus_route, sum(ridership) AS ridership, sum(transfers) AS transfers
WHERE transit_timestamp >= '2023-05-08T00:00:00' AND transit_timestamp < '2023-05-15T00:00:00'
GROUP BY transit_timestamp, bus_route LIMIT 100000

-- S2: routes present in May 2023 (data.ny.gov/58t6-89vi)
SELECT route_id, route_type, count(*) AS n WHERE year=2023 AND month=5
GROUP BY route_id, route_type LIMIT 5000

-- S2: missing values, thin samples and range (data.ny.gov/58t6-89vi)
SELECT count(*) AS n, count(timepoint_stop_latitude) AS lat, count(next_timepoint_stop_latitude) AS nlat,
       sum(case(bus_trip_count<5,1,true,0)) AS under5,
       min(average_road_speed) AS lo, max(average_road_speed) AS hi
WHERE year=2023 AND month=5

-- S2: routes in more than one borough, returns no rows (data.ny.gov/58t6-89vi)
SELECT route_id, count(distinct borough) AS b WHERE year=2023 AND month=5
GROUP BY route_id HAVING count(distinct borough)>1 LIMIT 1000

-- S3: routes and thin samples (data.ny.gov/4tpr-3bvc)
SELECT count(*) AS n, count(distinct route) AS routes,
       sum(case(trips_with_apc<3,1,true,0)) AS under3,
       max(load_percentage) AS max_load, sum(case(load_percentage>=1,1,true,0)) AS at_max

-- S4: complexes for the test week (data.ny.gov/wujg-7c2s)
SELECT transit_mode, station_complex_id, count(*) AS n, sum(ridership) AS riders
WHERE transit_timestamp >= '2023-05-08T00:00:00' AND transit_timestamp < '2023-05-15T00:00:00'
GROUP BY transit_mode, station_complex_id LIMIT 5000

-- S6: candidate duplicates (data.cityofnewyork.us/7ym2-wayt)
SELECT segmentid, direction, m, d, hh, mm, count(*) AS n WHERE yr=2023
GROUP BY segmentid, direction, m, d, hh, mm HAVING count(*)>1 LIMIT 50000

-- Chicago row counts: run on 5neh-572f, jyb9-n7fm and kf7e-cur8 (data.cityofchicago.org)
SELECT count(*) AS n
```

## Considered and not selected

| Dataset | Link | Basis for our view |
|---|---|---|
| Chicago 'L' station entries, daily | [5neh-572f](https://data.cityofchicago.org/d/5neh-572f) | Portal metadata |
| Chicago bus routes, daily | [jyb9-n7fm](https://data.cityofchicago.org/d/jyb9-n7fm) | Portal metadata |
| Chicago Traffic Tracker by region | [kf7e-cur8](https://data.cityofchicago.org/d/kf7e-cur8) | Portal metadata |
| TfL open data | [Terms](https://tfl.gov.uk/corporate/terms-and-conditions/transport-data-service) | Search results only |
| NYC TLC trip records | [TLC page](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) | Search results only |
| NYC DOT Traffic Speeds | [i4gi-tjb9](https://data.cityofnewyork.us/d/i4gi-tjb9) | Portal metadata |

## Tableau references

- [Tableau Desktop edition comparison](https://help.tableau.com/current/pro/desktop/en-us/desktop_comparison.htm)
- [Tableau Public FAQ](https://help.tableau.com/current/pro/desktop/en-us/public_faq.htm)
