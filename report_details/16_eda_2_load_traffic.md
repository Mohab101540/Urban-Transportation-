# 16. Exploratory Data Analysis

## 16.2 Express load, and traffic against bus speed

### 16.2.1 When are express buses full? (Q7)

![Express load by hour](../outputs/eda/q7_express_load.png)

The chart shows the 15 route directions with the fullest hours. Even there, high loads last only a few hours. `BXM7` southbound starts at 78% at 04:00 and is at 27% by 08:00.

Taken together, weekday express buses are fullest at 05:00, with a load of 46%, and again at 15:00, with 41%. Between them the load falls to 26% at 10:00. The early hours are fuller than the busy ones: at 07:00, when most trips are measured, the load is 42%.

### 16.2.2 Which direction is fuller?

| Home borough | Morning, 07:00 to 08:59 | Afternoon, 14:00 to 18:59 |
|---|---|---|
| Bronx | S 32%, N 17% | N 36%, S 17% |
| Queens | W 34%, E 6% | E 31%, W 13% |
| Brooklyn, routes running N and S | N 47% | S 48%, N 22% |
| Brooklyn, routes running E and W | W 37% | E 36%, W 15% |
| Staten Island | N 41%, S 49% | S 43%, N 39% |

A direction is missing if fewer than 30 trips were measured.

In the Bronx, Queens and Brooklyn, one direction is much fuller in the morning and the opposite one in the afternoon. The fuller morning direction points towards Manhattan. This fits journeys to work and back, but the data has no information on why people travel.

Staten Island is different, because both directions are well used. The southbound morning value comes from only 787 trips on 9 of the 29 routes, against 22,140 trips northbound, so it does not describe the whole borough.

This matters for planning. A bus that is almost empty may be the return trip of a full one, so it cannot simply be removed.

### 16.2.3 Which routes stay empty?

The emptiest route directions over the weekday are `BXM4` southbound (13.9%), `QM40` eastbound (14.2%) and `QM12` eastbound (14.2%). `QM12` eastbound never passes 17%, even in its fullest hour. Among the ten emptiest, eight are eastbound routes from Queens.

### 16.2.4 Weekdays and weekends

Only 29 of the 79 routes have weekend data. For the 55 route directions with both, the median load is 31% on weekdays and 22% at weekends. Comparing all weekday routes with all weekend routes would mix a change of day with a change of routes.

### 16.2.5 How we compared traffic with bus speed (Q9)

Q9 asks whether traffic volume and bus speed move together through the day on the counted streets. The difficulty is to find the buses that really pass a counter. A bus stop nearby (section 11.2.4) is not enough, because the stop may be on a crossing street. We accepted a bus segment only if:

1. both of its stops are named after the counted street;
2. the counter lies between the two stops, within 100 metres of the line between them;
3. the bus travels in the counted direction;
4. it is a local, limited or SBS bus. School buses run only around school hours, and express buses stop rarely, so both would change the speed for reasons other than traffic.

If two counters on one block fitted the same buses, we kept the one whose direction fits best. We fixed these rules before calculating any result, so that they could not be chosen to give a better answer.

Of 133 sites with usable weekday counts, **20 have a matching bus segment**. Two of them have no bus stop within 250 metres, because they lie between two stops that are further away. The others do not meet all four conditions. They include highways and bridges, where no local bus stops. The 20 sites have 66 counted days: 12 sites are in Brooklyn, 5 in Manhattan and 3 in the Bronx.

For each site and hour, we compared the average number of vehicles on weekdays with the bus speed in the same month.

### 16.2.6 Does speed fall when traffic rises?

![Vehicles and bus speed through the day](../outputs/eda/q9_day.png)

Over 24 hours, the two lines are almost mirror images. At 02:00, the number of vehicles is at 16% of its daytime average and bus speed is at 171%. During the day, they no longer mirror each other. The number of vehicles is about the same at 08:00 and at 16:00, but buses are clearly slower at 16:00.

![Link between vehicles and speed at each site](../outputs/eda/q9_sites.png)

Each row is one site. Over all hours, the link is negative at all 19 sites with enough hours. Between 07:00 and 19:59, it is less negative at every site that has both values, and even positive at 5 of the 20 sites.

Three of these five are on Flatbush Avenue northbound. There, most vehicles pass at 07:00 or 08:00, while buses are slowest at 13:00 or 14:00. The busiest and the slowest hour are the same at only 1 of the 20 sites. At 16 sites, the slowest hour is between 14:00 and 17:59.

**The answer to Q9 is therefore: partly.** Buses are faster at night, when few vehicles are counted. During the day, the number of vehicles alone does not tell us when buses are slow.
