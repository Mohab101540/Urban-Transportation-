# Questions and answers: subway, clusters and dashboards (Vincent)

Short answers for the discussion. Details are in the [report](../report/report.md) and in sections 8.3 to 19 of the [detailed notes](../report_details/README.md). Practise saying them in your own words.

## Cleaning and transformation

**How did you handle missing values?**
The source leaves out hours without riders. We filled gaps of up to six hours with zero, which gave 44,111 station-hours. Longer gaps, 41,849 station-hours, stay missing because the station may have been closed.

**Why six hours?**
It is our judgement, so we tested it. With 3 or 12 hours, the sum of the station averages moves by about 0.01%, and the 20 busiest stations stay the same.

**Did filling change the number of riders?**
No. Every added row has zero riders. The total is 1,147,147,510 before and after.

**What about the negative values?**
Three rows had negative transfers, all at one station on one day. We set them to zero. The number of riders was not affected.

**How did you handle outliers?**
We compared each hour with the same station's median for that weekday and hour, and flagged values more than 3 times away. The largest are at the Yankee Stadium station. These values look like real events, so we kept them.

**Why did you normalise?**
Stations differ from 52,362 riders a year to more than 42 million. We divided each hour by the station's daily total, so that the shapes can be compared.

## SQL (Q1, Q2 and Q3)

**Why not take the average of the ridership table directly?**
It has one row per station and hour. The average would give riders per station. We add up the whole city for each date first, and then take the average over the dates.

**How do you find how many stations carry half of the riders?**
With a running total. A window function adds the stations from the busiest downwards. 63 of 428 stations carry half.

**Why are holidays separate?**
A federal holiday has 60% of the subway riders of a weekday, which is close to a weekend. Mixing them in would lower the weekday average.

**How did you check the queries?**
We compared the queries and the ten Tableau views with separate Pandas results. All 70 comparisons match.

## Clustering (Q8)

**What is K-means, in simple words?**
It puts places with similar daily patterns into the same group. Each place is described by 24 numbers, the share of its riders in each hour. Each place joins the group whose average is closest.

**Why three groups of stations?**
The elbow method prefers three. The silhouette prefers two (0.50 against 0.36). We chose three because the third group cuts the unexplained variation from 42% to 29%. The lower silhouette means that stations change gradually from one type to the next.

**Are the groups stable?**
Yes. 96.5% of the stations stay in the same group if we use only one half of the year. Ten other starting points give almost the same groups.

**Do you scale the data before K-means?**
Yes. The shares put all places on the same scale, and all 24 numbers have the same unit.

**Does the Evening group prove that people commute?**
No. The pattern fits people returning home from Manhattan, but the data does not say why they travel.

## Dashboards

**Why did you choose Tableau, and is it connected to the database?**
The course uses Tableau. Tableau Public cannot connect to MySQL, so the workbook reads CSV files that come from SQL views. It contains a copy of the data and opens on any computer with Tableau.

**Why a heatmap for demand?**
It shows 168 hours of the week at once, and the peaks appear as dark blocks. A line chart would need seven lines.

**Why does the yearly trend not start at zero?**
It is an index with 100 as the average month. The differences between months would not be visible from zero. The chart says that the axis does not start at zero.

**Why do the four numbers at the top not change with the filters?**
They describe the whole city, so each can be checked against its SQL result.

**How do you know that the dashboards are correct?**
We compared totals, main values and filtered values with SQL and Pandas. All compared values agree. We did not compare every mark.

**What is the web dashboard?**
An additional version that opens in a browser without Tableau or internet. It has a side menu, filters for the whole page and exports to PDF, Excel and CSV. The Tableau workbook is the main dashboard.

**Why does the web dashboard have no login and no live data?**
The data is public and from 2023. A login or a live display would suggest something that the project does not have.

## Findings

**Which borough has the biggest problem?**
Manhattan is slowest, at 5.3 mph in the afternoon, and all 26 of its busy routes are also slow. Boroughs differ: in Queens, only 21 of 54 busy routes are slow.

**Why does `Q44+` appear on one list and not on the other?**
It is quick on average, but one of its segments is 32.5% slower at peak times and loses more bus time than any other. The average of a whole route can hide this.

## What to show in a demonstration

1. Dashboard 2 in `tableau/transportation_dashboard.twbx`: choose a borough, then point at a segment in the list.
2. Dashboard 3: point at the Evening line to see its stations on the map.
3. `web_dashboard/index.html` if Tableau does not open.
4. `python/cluster_patterns.py`: where the number of groups is chosen.
