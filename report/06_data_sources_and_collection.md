# 6. Dataset Sources and Description

This project studies New York City in 2023. It uses six public datasets from two official publishers: the Metropolitan Transportation Authority (MTA) and the New York City Department of Transportation (NYC DOT).

## 6.1 Why these datasets

Our questions compare how many people travel with how fast and how full the vehicles are. We therefore needed ridership, speed and capacity data that could be joined. The MTA publishes all three for buses, and all three record the route code and the hour of the day.

This shaped the scope of the project. Buses are the main subject because only they have all three measures. Subway data adds station demand, and traffic counts add vehicle volumes on a sample of streets. We chose 2023 because the express bus capacity data covers only April to September of that year.

We also considered London, New York taxi trips and Chicago. Chicago was the strongest alternative, but its bus ridership is published as daily totals for each route (Chicago Transit Authority, n.d.). Daily totals cannot show at what hour demand peaks, which is one of our main questions.

## 6.2 The six datasets

| | Dataset | Publisher | Rows used | One row describes |
|---|---|---|---|---|
| S1 | Bus Hourly Ridership (MTA, n.d.-a) | MTA | 3,723,000 | One route in one hour |
| S2 | Bus Route Segment Speeds (MTA, n.d.-b) | MTA | 5,809,047 | One street segment, by month, day of the week and hour |
| S3 | Express Bus Capacity (MTA, n.d.-c) | MTA | 49,336 | One express route and direction, by week, day type and hour |
| S4 | Subway Hourly Ridership (MTA, n.d.-d) | MTA | 3,662,892 | One station complex in one hour |
| S5 | Subway Stations and Complexes (MTA, n.d.-e) | MTA | 445 | One station complex |
| S6 | Automated Traffic Volume Counts (NYC DOT, n.d.) | NYC DOT | 85,106 | One street site and direction, usually for 15 minutes |

S1 holds the riders and transfers for 425 route codes in every hour of the year, 398,414,042 riders in total. It does not say which borough a route belongs to or what type of service it is.

S2 covers 346 routes and 3,210 stops. It divides each route into segments between timepoints, which are the major stops where buses are timed. Each row gives a segment's length, the average travel time and the number of bus trips behind that average. The averages are for a month, day of the week and hour, so S2 cannot describe a single date.

S3 covers 79 express routes over 26 weeks. It reports load, the average percentage of 55 seats that were occupied, at the point on the route where the bus is fullest. This is the only capacity data in the project, so we draw no conclusions about how full local buses or trains are.

S4 records 1,147,147,510 riders at 426 subway station complexes and 2 tram stations. S5 supplies the name, borough and coordinates of each subway complex.

S6 covers 127 street segments, typically with five days of counts each. It is a sample of streets and cannot describe traffic across the whole city.

## 6.3 How the datasets connect

We tested each join before committing to the datasets. The table shows the results.

| Join | Shared field | Result |
|---|---|---|
| Bus ridership to bus speeds | Route code | 346 routes and 99.998% of riders, after correcting four codes (section 10.1.3) |
| Express capacity to both bus tables | Route code | 79 of 79 routes |
| Subway ridership to stations | Complex number | 426 of 428, with only the two tram stations missing |
| Traffic counts to bus stops | Distance between them | 61 of 128 sites within 250 m, tested on one hour in May |

The traffic counts are the weakest link. They share no code with the bus data, so they can only be matched by location, and fewer than half of the sites are close to a bus stop in our speed data.

## 6.4 Terms of use and privacy

All six datasets are open data. The five MTA datasets are published under the OPEN-NY Terms of Use, which allow any lawful reuse without prior approval (State of New York, 2013). New York City states that there are no restrictions on the use of its open data (New York City Open Data, n.d.).

The data contains only totals. It has no names, card numbers or individual journeys, so the project does not process personal information.

# 7. Data Collection Methodology

## 7.1 Method

We collected all six datasets with one script, `python/download_data.py`, which requests them from the publishers' public interfaces (APIs). No file was downloaded or edited by hand, so any team member can repeat the process and get the same data.

A full year of ridership in one request was too large for the portal. The script asks for ridership one week at a time and for speeds one month at a time.

The ridership datasets also list every fare type separately, which makes one week of bus data 1,713,600 rows long. None of our questions depends on fare type, so we asked the portal to add the fare types together before sending the data. This request collects one week of bus ridership:

```sql
SELECT transit_timestamp, bus_route,
       sum(ridership) AS ridership, sum(transfers) AS transfers
WHERE transit_timestamp >= '2023-05-07T00:00:00'
  AND transit_timestamp < '2023-05-14T00:00:00'
GROUP BY transit_timestamp, bus_route
LIMIT 3000000
```

Downloads can fail or stop early without an error. The script treats an empty file, or one that reaches the row limit, as a failure and tries again up to five times. For every file it also saves the exact query, the row count, the download time and a checksum. A checksum is a code calculated from the file's contents, so it changes if the file changes.

## 7.2 Checking the collection

| Check | Result |
|---|---|
| Are the saved files intact? | All 135 files matched their checksums |
| Did the portal add the fare types correctly? | Yes. We downloaded 8 to 14 May with every fare type and added them ourselves. Every route-hour and station-hour matched |
| Is the year complete? | Bus ridership covers every hour of 2023, and bus speeds cover all 12 months |

The files were downloaded on 27 December 2026. The cleaning scripts read them and save their results in a separate folder, so the original data stays unchanged. The files are too large for the Git repository, which holds the download script instead.

## Sources cited in this section

- Chicago Transit Authority. (n.d.). *CTA - ridership - bus routes - daily totals by route* [Data set]. City of Chicago Data Portal. Retrieved December 27, 2026, from https://data.cityofchicago.org/d/jyb9-n7fm
- Metropolitan Transportation Authority. (n.d.-a). *MTA bus hourly ridership: 2020-2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/kv7t-n8in
- Metropolitan Transportation Authority. (n.d.-b). *MTA bus route segment speeds: 2023 - 2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/58t6-89vi
- Metropolitan Transportation Authority. (n.d.-c). *MTA express bus capacity: April 2023 - September 2023* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/4tpr-3bvc
- Metropolitan Transportation Authority. (n.d.-d). *MTA subway hourly ridership: 2020-2024* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/wujg-7c2s
- Metropolitan Transportation Authority. (n.d.-e). *MTA subway stations and complexes* [Data set]. State of New York Open Data. Retrieved December 27, 2026, from https://data.ny.gov/d/5f5g-n3cz
- New York City Department of Transportation. (n.d.). *Automated traffic volume counts* [Data set]. NYC Open Data. Retrieved December 27, 2026, from https://data.cityofnewyork.us/d/7ym2-wayt
- New York City Open Data. (n.d.). *Frequently asked questions*. Retrieved December 27, 2026, from https://www.nyc.gov/opendata/get-started/FAQs
- State of New York. (2013). *OPEN-NY terms of use*. https://data.ny.gov/download/77gx-ii52/application/pdf
