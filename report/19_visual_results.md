# 19. Visual Results

Sections 15 to 17 explain each result. This section shows the finished dashboards and what becomes visible when several charts are read together. The numbers in section 19.4 come from `python/dashboard_findings.py`, which reads the same files as the dashboards.

## 19.1 Mobility overview

![Dashboard 1, mobility overview](../tableau/dashboard1.png)

The two heatmaps show the working week. Both have dark blocks in the morning and afternoon from Monday to Friday, and pale rows at the weekend. The darkest hour is in the morning for buses and at 17:00 for the subway (section 16.1.5).

The trend shows that both modes fall in July and August and recover in September. They separate at the end of the year, when bus demand falls much further than subway demand (section 16.1.6).

The two lists and the map show a difference in geography. Eight of the ten busiest stations are in Manhattan, but only one of the ten busiest bus routes, `M15+`, belongs to it. Five are in Queens (section 16.3).

## 19.2 Congestion

![Dashboard 2, congestion](../tableau/dashboard2.png)

The table is darkest in the column for the afternoon peak, in every borough. Manhattan is the slowest at 5.3 mph. It also loses the most speed in the afternoon, 30% compared with the late evening (section 15.1.5).

The loss is not limited to a few streets. 69% of the segments lose at least a fifth of their speed at peak times, and the blue lines on the map appear in every borough.

The last chart answers Q9. At night the two lines move in opposite directions. During the day they do not: at 08:00 and at 16:00 almost the same number of vehicles pass, but buses are slower at 16:00. This chart covers only 14 counting sites on seven streets (section 16.2.6).

## 19.3 Demand and capacity

![Dashboard 3, demand and capacity](../tableau/dashboard3.png)

This dashboard separates three things that are easily confused. The top left chart shows which routes are busy and slow, the top right chart shows which express buses are full, and the lower half shows when places are used.

- **Busy and slow:** 102 of 346 routes have more riders and a lower speed than the median of their type. Section 15.2.4 explains the result.
- **Full:** the fullest hour of any express route reaches 82% of the seats, while the average over all measured trips, including weekends, is 36%. Section 15.2.5 lists the routes, and section 16.2 describes the two directions.
- **Daily patterns:** the five lines are the groups from section 16.3. On the map, the Evening stations form a compact centre in Manhattan, with Morning stations around it.

The blue Evening line and the blue circles on the map show the same 101 stations. They carry 45% of all weekday riders at stations.

## 19.4 What the dashboards show together

### 19.4.1 Boroughs have different problems

Choosing one borough after another on the three dashboards gives a different picture each time. The table compares the boroughs in one place. We calculated it from the files behind the dashboards.

| Borough | Busiest hour, bus | Busiest hour, subway | Subway riders, 14:00 to 18:59 | Segments that lose 30% or more | Busy routes that are also slow |
|---|---|---|---|---|---|
| Manhattan | 08:00 | **17:00** | 45.4% | 37.5% | **26 of 26** |
| Brooklyn | 07:00 | 08:00 | 32.4% | 35.2% | 34 of 43 |
| Bronx | 07:00 | 07:00 | 28.0% | 26.4% | 20 of 24 |
| Queens | 07:00 | 08:00 | 28.5% | 19.2% | 21 of 54 |
| Staten Island | 07:00 | 07:00 | 39.9% (two stations) | 15.9% | 0 of 17 |

The hours and the shares of riders are for weekdays. "Busy" and "slow" compare a route with the median of its type in the whole city. The last column counts all four route types together, while the chart on dashboard 3 shows one type at a time. The 22 routes with the borough "Other" are not shown.

- **In Manhattan, the afternoon matters most.** Its stations are busiest at 17:00, inside the period in which its buses are slowest. All 26 of its busy routes are also slow.
- **In the Bronx, Brooklyn and Queens, stations are busiest in the morning.** Their buses are nevertheless slowest in the afternoon.
- **Queens is different from Brooklyn.** Both have many busy routes, but most of those in Queens are quicker than the median, while most of those in Brooklyn are slower.
- **In Staten Island, no busy route is slow.** Its subway values come from only two stations and do not describe the borough.

The timing in Manhattan is an observation and not an explanation. The data does not show that one causes the other.

### 19.4.2 A route can look quick and still lose the most time

Dashboards 2 and 3 seem to disagree about `Q44+`. On dashboard 3 it is "busy and quick", because its average speed of 9.6 mph is above the median for Select Bus Service, 8.3 mph. On dashboard 2, one of its segments loses more bus time than any other in the city, 3,994 bus-hours in 2023.

Both are correct. Dashboard 3 compares the average speed of the whole day with other routes. Dashboard 2 compares a segment at peak times with the same segment late in the evening. `Q44+` is quick on average, but this segment is 32.5% slower at peak times.

| Ten busiest routes | Result |
|---|---|
| Busy and slow on dashboard 3 | 2 of 10: `M15+` and `B41` |
| With a segment in the top ten of dashboard 2 | 3 of 10: `Q44+`, `M15+` and `BX12+` |
| On both lists | 1 of 10: `M15+` |

The three routes in the second row hold six of the ten segments that lose the most bus time. That list favours long segments with many buses, so it shows where the most time is lost and not where buses are slowest.

For a planner, this means that average speed alone is not enough to choose a route for improvement. `M15+` is the only one of the ten busiest routes that stands out by both measures.

## 19.5 What the dashboards cannot show

- They describe 2023 only. One year cannot show a change from year to year, or whether a pattern repeats.
- They show what happens at the same time, and not what causes it.
- Bus riders are counted on whole routes, and speed on segments. We therefore know which routes are busy and slow, but not how many people sit in a bus on a slow segment.
- Seats are measured on express routes only, from April to September. The dashboards say nothing about crowding on local buses or in the subway.
