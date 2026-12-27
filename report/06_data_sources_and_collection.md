# 6. Dataset Sources and Description

This project studies New York City in 2023. It uses six public datasets from two official publishers: the Metropolitan Transportation Authority (MTA) and the New York City Department of Transportation (NYC DOT).

## 6.1 Why these datasets

The project needed ridership, speed and capacity data that could be joined, not only studied side by side. The MTA publishes all three for buses, and they share a **route code and an hour of the day**.

Two decisions follow from this:

- **Buses are the centre of the project.** Subway data adds station demand, and traffic counts add vehicle volumes on a sample of streets.
- **The study year is 2023.** The express bus capacity data covers only April to September 2023, so no other year allows all the sources to overlap.

Chicago was the strongest alternative. We rejected it because its ridership data is daily, so it cannot show at what hour demand peaks.

## 6.2 The six datasets

| | Dataset | Publisher | Rows used | One row describes |
|---|---|---|---|---|
| S1 | Bus Hourly Ridership (MTA, n.d.-a) | MTA | 3,723,000 | One route in one hour |
| S2 | Bus Route Segment Speeds (MTA, n.d.-b) | MTA | 5,809,047 | One street segment, by month, day of the week and hour |
| S3 | Express Bus Capacity (MTA, n.d.-c) | MTA | 49,336 | One express route and direction, by week, day type and hour |
| S4 | Subway Hourly Ridership (MTA, n.d.-d) | MTA | 3,662,892 | One station complex in one hour |
| S5 | Subway Stations and Complexes (MTA, n.d.-e) | MTA | 445 | One station complex |
| S6 | Automated Traffic Volume Counts (NYC DOT, n.d.) | NYC DOT | 85,106 | One street site and direction, usually for 15 minutes |

Together, S1 and S4 record 398,414,042 bus riders and 1,147,147,510 subway and tram riders in 2023.

**S1, bus ridership.** Holds the riders and transfers for 425 route codes in every hour of the year. It does not give a borough or a route type.

**S2, bus speeds.** Covers 346 routes and 3,210 stops. A segment is the stretch between two timepoints, which are the main stops where buses are timed. Each row gives the distance, the average travel time and the number of bus trips behind it. Rows are averages for a month, day of the week and hour, **not a record of single days**.

**S3, express bus capacity.** Covers 79 express routes over 26 weeks. Load is the average percentage of 55 seats that were occupied. It is the only capacity data in the project, so we make no capacity claims about other buses or the subway.

**S4 and S5, subway.** S4 covers 426 station complexes and 2 tram stations. S5 supplies station names, boroughs and coordinates.

**S6, traffic counts.** Covers 127 street segments, typically with five days of counts each. This is a sample, so it cannot describe traffic across the whole city.

## 6.3 How the datasets connect

We tested every join before choosing the data.

| Join | Shared field | Result over the full year |
|---|---|---|
| Bus ridership to bus speeds | Route code | 346 routes, 99.998% of riders, after four codes were corrected (section 10.1.3) |
| Express capacity to both bus tables | Route code | 79 of 79 routes |
| Subway ridership to stations | Complex number | 426 of 428. Only the two tram stations are missing |
| Traffic counts to bus stops | Distance between them | 61 of 128 sites within 250 m, tested on one hour in May |

## 6.4 Terms of use and privacy

All six datasets are open data. The MTA datasets fall under the OPEN-NY Terms of Use, which allow lawful reuse. For the traffic counts, NYC's Open Data FAQ states that there are no restrictions on use. Neither publisher guarantees accuracy, which is one reason for the checks in section 10.

The data contains totals only. It has no names, card numbers or individual journeys.

# 7. Data Collection Methodology

## 7.1 Method

One script, `python/download_data.py`, collects all the data through the publishers' public interfaces (APIs). Nothing was downloaded or edited by hand, so any team member can repeat the process.

1. **Split the requests.** Ridership is requested by week and speeds by month. A full year in one request was too large for the portal.
2. **Reduce the size safely.** S1 and S4 list each fare type separately: one week of bus data has 1,713,600 rows. We asked the portal to add the fare types together, because no question in this project depends on them.
3. **Retry failures.** A failed request is tried up to five times, with a longer wait each time.
4. **Reject incomplete files.** An empty response, or one that reaches the row limit, counts as a failure.
5. **Record the evidence.** For each file, a manifest stores the exact query, row count, download time and a checksum, which is a code that changes if the file changes.

This request collects one week of bus ridership:

```sql
SELECT transit_timestamp, bus_route,
       sum(ridership) AS ridership, sum(transfers) AS transfers
WHERE transit_timestamp >= '2023-05-07T00:00:00'
  AND transit_timestamp < '2023-05-14T00:00:00'
GROUP BY transit_timestamp, bus_route
LIMIT 3000000
```

## 7.2 Checking the collection

| Check | Result |
|---|---|
| Are the saved files intact? | All 135 files matched their checksums |
| Did the portal add the fare types correctly? | Yes. We downloaded 8-14 May in full detail and added it ourselves. Every route-hour and station-hour matched |
| Is the year complete? | Bus ridership covers every hour of 2023, and bus speeds cover all 12 months |

The files were downloaded on 27 December 2026. They are never edited: cleaning reads them and writes its results elsewhere. They are too large for the Git repository, so the repository holds the script instead.

## Sources cited in this section

- Metropolitan Transportation Authority. (n.d.-a). *MTA bus hourly ridership: 2020-2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/kv7t-n8in
- Metropolitan Transportation Authority. (n.d.-b). *MTA bus route segment speeds: 2023 - 2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/58t6-89vi
- Metropolitan Transportation Authority. (n.d.-c). *MTA express bus capacity: April 2023 - September 2023* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/4tpr-3bvc
- Metropolitan Transportation Authority. (n.d.-d). *MTA subway hourly ridership: 2020-2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/wujg-7c2s
- Metropolitan Transportation Authority. (n.d.-e). *MTA subway stations and complexes* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/5f5g-n3cz
- New York City Department of Transportation. (n.d.). *Automated traffic volume counts* [Data set]. NYC Open Data. Retrieved December 27, 2026, from https://data.cityofnewyork.us/d/7ym2-wayt
- New York City Open Data. (n.d.). *Frequently asked questions*. Retrieved December 27, 2026, from https://www.nyc.gov/opendata/get-started/FAQs
- State of New York. (2013). *OPEN-NY terms of use*. https://data.ny.gov/download/77gx-ii52/application/pdf
