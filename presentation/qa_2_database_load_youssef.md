# Questions and answers: database, express load and traffic (Youssef)

Short answers for the discussion. Details are in the [report](../report/report.md) and in sections 8.2 to 17.2 of the [detailed notes](../report_details/README.md). Practise saying them in your own words.

## Cleaning and transformation

**What was wrong with the express capacity data?**
Nothing was missing, but many values are weak. 38% of the rows rest on fewer than 3 measured trips. We flagged them and weight every average by the number of trips.

**Why is weighting needed?**
A load measured on one bus should not count as much as a load measured on fifty. For the whole table, the simple average is 29% and the weighted average is 36%.

**12 rows show a load of 100%. Are those full buses?**
We do not report them as full. Each one rests on 1 or 2 trips. Without the flagged rows, the highest load is 99%.

**Did you remove duplicates from the traffic counts?**
No. Four street segments have two different volumes for the same 15 minutes. They come from two recorders. We separated them, flagged them and left them out of Q9, because we do not know what each recorder measured.

**What is the dead counter?**
Site `115413-N` reports zero vehicles for 15 days. The counter may have failed, or the street may have been closed. We cannot tell, so we flagged these days and left them out of Q9.

**How did you put the traffic sites on a map?**
Their coordinates use the New York State Plane system in feet. We converted them to latitude and longitude with the pyproj library, and checked on a map that all 150 sites land in the right borough.

## Database design

**Why MySQL, and why 17 tables?**
The course asks for a relational database. The six sources have different levels of detail, so each kind of measurement has its own table. Six reference tables describe routes, stops, segments, stations, counting sites and dates. The others hold measurements, summaries, clusters and one link table.

**Which normal form is it?**
The design follows the idea of third normal form: each fact is stored once, in the table it belongs to. The name of a stop, for example, is only in `bus_stops`. We made exceptions on purpose. `calendar` holds the name of each day next to its number, `bus_segment_speeds` holds the calculated speed, and three summary tables repeat results. They save time and prevent a wrong join.

**What is a primary key? Give an example.**
It makes each row unique. In `bus_ridership` it is the route, the date and the hour together.

**What is a foreign key? Give an example.**
It makes sure that a value exists in another table. A ridership row needs a route that exists in `bus_routes`. There are 19 foreign keys.

**Where is a many-to-many relationship?**
Between counting sites and bus stops. A site can be near many stops, and a stop near many sites. `site_stop_links` stores one row for each pair, with the distance.

**How does the database protect the data?**
With foreign keys, `NOT NULL` and `CHECK` rules. We tried to insert five bad rows: a repeated date, an unknown route, hour 24, a load of 120%, and a linked stop too far away. MySQL refused all five.

**How do you know that everything was loaded?**
The loader compares each table with its file: rows, filled values and totals. All 283 comparisons match, for 13,246,378 rows.

**Is the password in the repository?**
No. It is in a local `.env` file that Git ignores.

## SQL (Q6 and Q7)

**Why can you not join riders and speeds directly?**
Riders are recorded for a whole route and speed for each segment. A route with 20 segments would have its riders counted 20 times. We add up each side to one row per route, and then join.

**How did you calculate a median in MySQL?**
MySQL has no median function. `ROW_NUMBER` numbers the routes from lowest to highest, and we take the middle one. If the number is even, we average the two in the middle.

**Why compare routes only with their own type?**
Express buses use highways. Next to a local bus they would look quick for the wrong reason.

**What does "busy and slow" mean?**
More riders than the median of its type, and a lower speed than the median of its type. 102 of 346 routes meet both conditions, and they carry 47.6% of the riders.

**Are busy routes always slower?**
No. For local routes the rank correlation is -0.35, which is moderate. For limited routes it is -0.69, but there are only 21. For express routes, busier ones are slightly faster.

**Why does an hour need 30 measured trips?**
One bus can be full by chance. Without the rule, the fullest hour would be `SIM7` at 13:00 with 100%, measured on a single bus.

**How did you check the queries?**
We calculated the results again in Pandas. All 16 comparisons match.

## Findings

**Are express buses crowded?**
Rarely, on average. The average load is 36%, and only 5 of 158 route directions reach 70% in their fullest hour. Each value is an average of many buses, so single buses can be fuller.

**Then should the empty buses be removed?**
No. An empty bus can be the return trip of a full one. `QM12` eastbound never passes 17%, but westbound it reaches 48% at 07:00.

**Do more vehicles mean slower buses?**
Partly. Over 24 hours the link is strong: the median correlation of 19 sites is -0.83. During the day it is only -0.26 at 20 sites. The number of vehicles alone does not explain slow buses.

**Why only 20 sites?**
The buses must really pass the counter: same street, same direction, and the counter between two stops. Of 133 sites with usable counts, 20 meet these conditions. None is in Queens or Staten Island.

**Can few vehicles mean a traffic jam?**
Yes. In a jam, few vehicles pass the counter although the street is full. This is one reason why the daytime link may be weak.

## What to show in a demonstration

1. `outputs/database/er_diagram.png`: the relationships, starting from `bus_routes`.
2. `sql/schema.sql`: the table `express_load`, with its keys and `CHECK` rules.
3. `sql/q6_q7.sql`: query `q6_1`.
4. `tests/test_database.py`: the five bad rows. It needs MySQL to be running.
