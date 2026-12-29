# Questions and answers: bus data (Mohab)

Short answers for the discussion. Details are in the [report](../report/report.md) and the [detailed notes](../report_details/README.md). Practise saying them in your own words.

## The project

**What problem does the project solve?**
A city cannot improve every bus route at once. We find when and where most people travel, where buses are slowest, and which express routes run close to full. This shows where improvements could help the most people.

**Why New York, and why 2023?**
New York publishes riders, speeds and capacity with the same route code and hour, so they can be joined. 2023 is the only year in which all of these datasets overlap, because the express capacity data covers only April to September 2023.

**Is the data real-time?**
No, it is historical. The project theme mentions both, but peak patterns need a full year of history. We list this as a limitation.

## Cleaning

**How did you handle missing values?**
There were two kinds.
- Two stops have no name or coordinates. They are missing in every row, so nothing in the data could be used to estimate them. We flagged them and left them off maps.
- The hidden kind was zeros. 39% of ridership rows are zero, but many are filler for hours when no bus runs. We used the recorded bus trips to separate true zeros from filler.

**Why did you not fill missing values with the average?**
An average stop location means nothing, and an average number of riders in an hour without buses would be invented data.

**How did you find outliers?**
We tested the z-score and IQR rules from the course. Most of what they flagged was simply fast roads (85% for the z-score), and they found no unusually slow buses. We used our own rule instead: a speed more than 3 times above or below that segment's own median. It flagged 4,021 rows.

**Why did you keep the outliers?**
A very slow bus can be real. Removing them changes the average speed in any hour by at most 0.07 mph, so the results do not depend on them.

**Did you remove duplicates?**
We tested the rows that looked like duplicates. Of 91,992 groups, only 2 had identical times and trip counts. They were parts of the same hour, so we combined them. Deleting them would have lost real trips.

**How do you know that cleaning did not damage the data?**
The program compares totals before and after, and stops if they differ. Riders were 398,414,042 before and after. All 13 checks pass, and 7 tests check the rules on small examples.

## Transformation

**Why not take the average of the speeds?**
It gives the wrong answer. On route M1 in our example, 20 trips ran at 3.93 mph and 6 at 8.68. The simple average is 6.31, but total distance divided by total time is 4.50.

**What normalisation did you use?**
We divided each hour's riders by the route's weekday total. Each route adds up to 1, so big and small routes can be compared by pattern. A share is also easier to explain than a z-score: it is the percentage of riders who travel in that hour.

**What encoding did you use?**
Days became 1 to 7, because they have an order. Hours were grouped into periods. Boroughs and route types kept their names, because numbers would suggest an order that does not exist.

**How did you define peak hours?**
From the data. An hour is peak if it has at least 1.5 times an even share of weekday riders. That gives 07:00-08:59 and 14:00-18:59.

**What was the hardest part of joining the data?**
Ridership is recorded by date, but speeds are averages by month, weekday and hour, and a route has many segments. Joining them directly would count the same riders many times. We brought both to the same level first, then checked that the total number of riders had not changed.

## SQL (Q4 and Q5)

**Explain one of your queries.**
`q4_2` finds the slowest hour of each street segment. The first step calculates the speed for each segment and hour. The second uses `ROW_NUMBER` to order the hours of each segment from slowest to fastest. The last step counts how often each hour comes first. The result is that 72% of segments are slowest between 14:00 and 17:59.

**Why use a window function and not only `GROUP BY`?**
`GROUP BY` can find the lowest speed of a segment, but not directly the hour in which it happened. `ROW_NUMBER` keeps the hour.

**What is the difference between `WHERE` and `HAVING`?**
`WHERE` filters rows before grouping, such as weekdays only. `HAVING` filters groups afterwards, such as segments with at least 250 trips.

**Which joins did you use, and why?**
Inner joins, because every speed row has a segment, every segment has a route, and every stop we use has a name. `bus_stops` is joined twice: once for the first stop and once for the last.

**How did you check the queries?**
We calculated every result again in Pandas. All 13 comparisons matched.

**Did you run them in MySQL?**
Yes. All six queries ran in the project's MySQL database, and the results matched Pandas and DuckDB. We used DuckDB first because it reads the cleaned files directly, so the queries could be tested before the database was ready.

## Findings

**What is your most important finding?**
Buses are slowest in the afternoon, not in the morning. Demand is highest at 07:00, but local buses are slowest at 15:00, and 77% of segments lose more speed in the afternoon peak than in the morning.

**Do buses and the subway peak at the same time?**
No. Buses are busiest at 07:00 and the subway at 17:00. In the morning, the subway peaks an hour later, at 08:00. We compared shares of riders, because the subway carries 2.8 times as many people.

**Do the seasons affect both?**
Both fall in summer. In December, bus demand is 12% below its average month, while the subway is 1% above. With one year of data, we cannot say whether that repeats.

**Does this prove that traffic slows the buses?**
No. The travel times include stops, so boarding passengers also slow buses down. We say "bus speed" and not "traffic".

**Why compare with 21:00-23:59?**
Streets are quieter then, and buses still run. It is not perfectly free-flowing traffic, so the real loss may be larger. With other quiet hours the loss is between 22% and 32%, so we say "about a quarter".

**What do you recommend from the bus speed results?**
First repeat the measurements with newer data. Then study the segments that lose the most bus time, such as `Q44+` on Main Street and `M15+` on 1 and 2 Avenue, and make sure that bus priority covers the whole **afternoon**. The slowest streets, such as 8 Avenue near 34 Street, are not among the 20 segments that lose the most time. Before choosing a measure, check on site whether traffic or boarding causes the delay, because our data cannot separate them.

**What are the limits of your part?**
- One year cannot show whether the seasons repeat.
- Speeds are monthly averages, so we cannot study a single day.
- Published speeds stop at 40 mph, so highway speeds may be understated.
- "No service" is inferred from recorded trips and not from a timetable.

## What to show in a demonstration

1. `python/clean_bus.py`: the rule for zeros, `service_status`.
2. `outputs/cleaning/bus_quality.json`: the totals before and after.
3. `sql/q4_q5.sql`: query `q4_2`.
4. `python python/run_q4_q5.py`: runs the queries in DuckDB and prints the checks in about 10 seconds. Add `--mysql` to run them in the project database, which takes about a minute and needs MySQL to be running.

If a question is about the database design, let Youssef answer. If it is about cleaning the subway data, stations or the dashboards, let Vincent answer.
