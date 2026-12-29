# 2. Abstract

Bus operators must decide which routes to improve, but public data on riders, speed and crowding is published in separate files that do not fit together. This project combines six open datasets on New York City in 2023, from the Metropolitan Transportation Authority and the New York City Department of Transportation, to study how the three interact.

We collected and cleaned the data with Python and loaded 13.2 million rows into a MySQL database with 17 tables. We answered nine questions with SQL queries, statistical summaries and K-means clustering, and presented the results in three Tableau dashboards. The queries were checked against separate calculations in Pandas.

The data records 398 million bus riders in the year and 1.15 billion subway and tram riders. Bus demand is highest at 07:00 on weekdays, but buses are slowest in the afternoon in every borough. At peak times they are about 25% slower than late in the evening, which adds up to 1.09 million bus-hours in the year. Of 346 bus routes, 102 combine high demand with low speed for their type. Express buses use 36% of their seats on average, and only five of 158 route directions reach 70% in their fullest hour. At 20 counting sites, vehicle numbers explain little of the change in bus speed during the day.

We recommend repeating the measurements with newer data first, because the network changed in 2025. Operators should then study the few segments that lose the most bus time, check that bus priority covers the whole afternoon, and plan express seats by direction and hour. The results describe paid journeys in one year and do not prove what makes buses slow.
