-- Q1: When does demand peak, by hour and weekday?
-- Q2: How does demand change through the year?
-- Q3: Which routes and stations carry the most people?
-- Owner: Vincent. Written for MySQL 8.0.
--
-- Tables: calendar, bus_ridership, bus_routes, subway_ridership, station_complexes
-- (columns are described in documentation/data_dictionary.md)
--
-- Rules used in every query
--   * Q1 and Q2 first add up the whole city for each date, and only then take averages.
--     AVG(ridership) on the tables would give riders per route or per station.
--   * Federal holidays are not weekdays. They have their own day type.
--   * The two tram stations are left out of the subway in Q1 and Q2. They stay in Q3,
--     because they are places in the station list.
--   * Q3 ranks by the riders of the whole year. The weekday and weekend averages next to the
--     ranking divide by calendar days, not by the days that have a row. A closed station
--     carried nobody, so it should not get a higher average for being closed.


-- name: q1_1_riders_by_hour_and_day
-- Question: How many people travel in each hour of each day of the week?
-- How:      The CTE adds up all routes, and all stations, for every date and hour. AVG then
--           takes the average over the dates. Sunday 02:00 has one date fewer, because the
--           clocks skipped that hour on 12 March, and AVG handles it correctly.
-- Limits:   Federal holidays are left out.
-- Read it:  One row per mode, day and hour. The largest number is the busiest hour.
-- Result:   Wednesday 07:00 for buses (129,175 riders) and Tuesday 17:00 for the subway
--           (389,150).
WITH city AS (
    SELECT 'Bus' AS mode, date_key, hour, SUM(ridership) AS riders
    FROM bus_ridership
    GROUP BY date_key, hour
    UNION ALL
    SELECT 'Subway', r.date_key, r.hour, SUM(r.ridership)
    FROM subway_ridership AS r
    INNER JOIN station_complexes AS s ON s.complex_id = r.complex_id
    WHERE s.mode = 'subway'
    GROUP BY r.date_key, r.hour
)
SELECT t.mode, c.day_number, c.day_of_week, t.hour,
       COUNT(*) AS days,
       ROUND(AVG(t.riders), 1) AS riders_per_hour
FROM city AS t
INNER JOIN calendar AS c ON c.date_key = t.date_key
WHERE NOT c.is_federal_holiday
GROUP BY t.mode, c.day_number, c.day_of_week, t.hour
ORDER BY t.mode, c.day_number, t.hour;


-- name: q1_2_weekday_peak_hours
-- Question: Which weekday hours are peak hours, for buses and for the subway?
-- How:      Each hour becomes a share of the mode's own weekday riders, so the two modes can
--           be compared although the subway is larger. SUM() OVER adds up the 24 hours, and
--           RANK() orders them.
-- Rule:     An even spread would give each hour 1/24 of the riders. An hour is a peak hour if
--           it has at least 1.5 times that.
-- Read it:  place 1 is the busiest hour. is_peak_hour is 1 for a peak hour.
-- Result:   Both modes have peaks at 07:00 and 08:00. The afternoon peak starts at 14:00 for
--           buses and at 15:00 for the subway, and lasts until 18:59 for both.
WITH hourly AS (
    SELECT 'Bus' AS mode, r.hour, SUM(r.ridership) AS riders
    FROM bus_ridership AS r
    INNER JOIN calendar AS c ON c.date_key = r.date_key
    WHERE c.day_type = 'Weekday'
    GROUP BY r.hour
    UNION ALL
    SELECT 'Subway', r.hour, SUM(r.ridership)
    FROM subway_ridership AS r
    INNER JOIN calendar AS c ON c.date_key = r.date_key
    INNER JOIN station_complexes AS s ON s.complex_id = r.complex_id
    WHERE c.day_type = 'Weekday' AND s.mode = 'subway'
    GROUP BY r.hour
)
SELECT mode, hour,
       ROUND(100.0 * riders / SUM(riders) OVER (PARTITION BY mode), 2) AS percent_of_riders,
       RANK() OVER (PARTITION BY mode ORDER BY riders DESC) AS place,
       CASE WHEN 24.0 * riders >= 1.5 * SUM(riders) OVER (PARTITION BY mode)
            THEN 1 ELSE 0 END AS is_peak_hour
FROM hourly
ORDER BY mode, hour;


-- name: q1_3_riders_by_day_type
-- Question: How do weekends and holidays compare with weekdays?
-- How:      The CTE adds up each date. AVG gives riders per day, and FIRST_VALUE() puts the
--           weekday average next to every row, so each day type can be divided by it.
-- Read it:  percent_of_weekday is 100 for weekdays. These are the KPI values of dashboard 1.
-- Result:   A weekend day has 54% of weekday riders on buses and 58% on the subway.
WITH daily AS (
    SELECT 'Bus' AS mode, date_key, SUM(ridership) AS riders
    FROM bus_ridership
    GROUP BY date_key
    UNION ALL
    SELECT 'Subway', r.date_key, SUM(r.ridership)
    FROM subway_ridership AS r
    INNER JOIN station_complexes AS s ON s.complex_id = r.complex_id
    WHERE s.mode = 'subway'
    GROUP BY r.date_key
),
averages AS (
    SELECT d.mode, c.day_type, COUNT(*) AS days,
           SUM(d.riders) AS riders_2023, AVG(d.riders) AS riders_per_day
    FROM daily AS d
    INNER JOIN calendar AS c ON c.date_key = d.date_key
    GROUP BY d.mode, c.day_type
)
SELECT mode, day_type, days, riders_2023,
       ROUND(riders_per_day, 0) AS riders_per_day,
       ROUND(100.0 * riders_per_day / FIRST_VALUE(riders_per_day) OVER (
           PARTITION BY mode ORDER BY CASE day_type WHEN 'Weekday' THEN 1 ELSE 2 END, day_type), 1)
           AS percent_of_weekday
FROM averages
ORDER BY mode, riders_per_day DESC;


-- name: q2_1_riders_by_month
-- Question: How does demand change from month to month?
-- How:      AVG with CASE puts weekdays and weekends side by side. A month with more weekends
--           would otherwise look quieter. LAG() reads the previous month, and the window AVG
--           gives the mode's average month.
-- Limits:   One year cannot show whether a pattern repeats every year.
-- Read it:  weekday_index is 100 for an average month. percent_change compares weekdays with
--           the month before, so it is empty for January.
-- Result:   Weekday demand on buses is highest in May and lowest in December. On the subway
--           it is highest in October and lowest in August.
WITH daily AS (
    SELECT 'Bus' AS mode, date_key, SUM(ridership) AS riders
    FROM bus_ridership
    GROUP BY date_key
    UNION ALL
    SELECT 'Subway', r.date_key, SUM(r.ridership)
    FROM subway_ridership AS r
    INNER JOIN station_complexes AS s ON s.complex_id = r.complex_id
    WHERE s.mode = 'subway'
    GROUP BY r.date_key
),
monthly AS (
    SELECT d.mode, c.month,
           AVG(CASE WHEN c.day_type = 'Weekday' THEN d.riders END) AS weekday_riders,
           AVG(CASE WHEN c.day_type = 'Weekend' THEN d.riders END) AS weekend_riders
    FROM daily AS d
    INNER JOIN calendar AS c ON c.date_key = d.date_key
    GROUP BY d.mode, c.month
)
SELECT mode, month,
       ROUND(weekday_riders, 0) AS weekday_riders_per_day,
       ROUND(weekend_riders, 0) AS weekend_riders_per_day,
       ROUND(100.0 * weekday_riders / AVG(weekday_riders) OVER (PARTITION BY mode), 1)
           AS weekday_index,
       ROUND(100.0 * weekday_riders
             / LAG(weekday_riders) OVER (PARTITION BY mode ORDER BY month) - 100, 1)
           AS percent_change
FROM monthly
ORDER BY mode, month;


-- name: q3_1_busiest_routes
-- Question: Which bus routes carry the most people?
-- How:      The CTE adds up each route's year. RANK() orders the routes, and a running SUM()
--           adds the share of each route to the shares of the busier ones.
-- Limits:   M15 and M15+ have separate codes, so they are two routes here.
-- Read it:  place 1 is the busiest route. percent_so_far shows how much of all bus demand
--           the routes down to this row carry together.
-- Result:   Q58 is first with 6.6 million riders, just ahead of M15+ with 6.5 million.
WITH totals AS (
    SELECT r.route_id, SUM(r.ridership) AS riders,
           SUM(CASE WHEN c.day_type = 'Weekday' THEN r.ridership ELSE 0 END) AS weekday_riders,
           SUM(CASE WHEN c.day_type = 'Weekend' THEN r.ridership ELSE 0 END) AS weekend_riders
    FROM bus_ridership AS r
    INNER JOIN calendar AS c ON c.date_key = r.date_key
    GROUP BY r.route_id
)
SELECT RANK() OVER (ORDER BY t.riders DESC) AS place,
       t.route_id, b.borough, b.primary_route_type,
       t.riders AS riders_2023,
       ROUND(t.weekday_riders / (SELECT COUNT(*) FROM calendar WHERE day_type = 'Weekday'), 0)
           AS weekday_riders_per_day,
       ROUND(t.weekend_riders / (SELECT COUNT(*) FROM calendar WHERE day_type = 'Weekend'), 0)
           AS weekend_riders_per_day,
       ROUND(100.0 * t.riders / SUM(t.riders) OVER (), 2) AS percent_of_riders,
       ROUND(100.0 * SUM(t.riders) OVER (ORDER BY t.riders DESC, t.route_id
                                         ROWS UNBOUNDED PRECEDING)
             / SUM(t.riders) OVER (), 2) AS percent_so_far
FROM totals AS t
INNER JOIN bus_routes AS b ON b.route_id = t.route_id
ORDER BY place, t.route_id
LIMIT 20;


-- name: q3_2_busiest_stations
-- Question: Which subway stations do the most people enter?
-- How:      The same steps as for routes.
-- Limits:   The data counts people entering, not people leaving. Two stations are both
--           called 34 St-Penn Station, because they are separate stations. 19 of the 21
--           Staten Island stations have no data.
-- Read it:  place 1 is the busiest station.
-- Result:   Times Sq-42 St is first with 42.7 million riders, then Grand Central-42 St with
--           30.2 million.
WITH totals AS (
    SELECT r.complex_id, SUM(r.ridership) AS riders,
           SUM(CASE WHEN c.day_type = 'Weekday' THEN r.ridership ELSE 0 END) AS weekday_riders,
           SUM(CASE WHEN c.day_type = 'Weekend' THEN r.ridership ELSE 0 END) AS weekend_riders
    FROM subway_ridership AS r
    INNER JOIN calendar AS c ON c.date_key = r.date_key
    GROUP BY r.complex_id
)
SELECT RANK() OVER (ORDER BY t.riders DESC) AS place,
       t.complex_id, s.name, s.borough,
       t.riders AS riders_2023,
       ROUND(t.weekday_riders / (SELECT COUNT(*) FROM calendar WHERE day_type = 'Weekday'), 0)
           AS weekday_riders_per_day,
       ROUND(t.weekend_riders / (SELECT COUNT(*) FROM calendar WHERE day_type = 'Weekend'), 0)
           AS weekend_riders_per_day,
       ROUND(100.0 * t.riders / SUM(t.riders) OVER (), 2) AS percent_of_riders,
       ROUND(100.0 * SUM(t.riders) OVER (ORDER BY t.riders DESC, t.complex_id
                                         ROWS UNBOUNDED PRECEDING)
             / SUM(t.riders) OVER (), 2) AS percent_so_far
FROM totals AS t
INNER JOIN station_complexes AS s ON s.complex_id = t.complex_id
ORDER BY place, t.complex_id
LIMIT 20;


-- name: q3_3_places_carrying_half
-- Question: Is demand spread out, or do a few places carry most of it?
-- How:      A running SUM() goes down the list from the busiest place. A place is needed if
--           the busier ones together have not reached half of all riders yet.
-- Read it:  places_for_half places carry half of the riders. The smaller this number is
--           compared with all places, the more concentrated the demand.
-- Result:   63 of 347 bus routes and 63 of 428 stations carry half of the riders.
WITH totals AS (
    SELECT 'Bus routes' AS kind, route_id AS place_id, SUM(ridership) AS riders
    FROM bus_ridership
    GROUP BY route_id
    UNION ALL
    SELECT 'Stations', complex_id, SUM(ridership)
    FROM subway_ridership
    GROUP BY complex_id
),
running AS (
    SELECT kind, riders,
           SUM(riders) OVER (PARTITION BY kind) AS all_riders,
           SUM(riders) OVER (PARTITION BY kind ORDER BY riders DESC, place_id
                             ROWS UNBOUNDED PRECEDING) AS riders_so_far
    FROM totals
)
SELECT kind, COUNT(*) AS places,
       SUM(CASE WHEN 2 * (riders_so_far - riders) < all_riders THEN 1 ELSE 0 END)
           AS places_for_half,
       ROUND(100.0 * SUM(CASE WHEN 2 * (riders_so_far - riders) < all_riders THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS percent_of_places
FROM running
GROUP BY kind
ORDER BY kind;


-- name: q3_4_riders_by_borough
-- Question: Which boroughs carry the most riders, and what is the busiest place in each?
-- How:      ROW_NUMBER() with PARTITION BY starts a new ranking in every borough. The last
--           step adds up the borough and keeps the name that came first.
-- Limits:   A bus route has one home borough, but may enter another. Stations do not have
--           this problem.
-- Read it:  percent_of_riders adds up to 100 for routes, and to 100 for stations.
-- Result:   Queens has the most bus riders (32.4%), and Manhattan the most station riders
--           (55.5%).
WITH totals AS (
    SELECT 'Bus routes' AS kind, b.borough, b.route_id AS name, SUM(r.ridership) AS riders
    FROM bus_ridership AS r
    INNER JOIN bus_routes AS b ON b.route_id = r.route_id
    GROUP BY b.borough, b.route_id
    UNION ALL
    SELECT 'Stations', s.borough, s.name, SUM(r.ridership)
    FROM subway_ridership AS r
    INNER JOIN station_complexes AS s ON s.complex_id = r.complex_id
    GROUP BY s.borough, s.name
),
ranked AS (
    SELECT kind, borough, name, riders,
           ROW_NUMBER() OVER (PARTITION BY kind, borough ORDER BY riders DESC, name) AS place
    FROM totals
)
SELECT kind, borough, COUNT(*) AS places, SUM(riders) AS riders_2023,
       ROUND(100.0 * SUM(riders) / SUM(SUM(riders)) OVER (PARTITION BY kind), 1)
           AS percent_of_riders,
       MAX(CASE WHEN place = 1 THEN name END) AS busiest_place
FROM ranked
GROUP BY kind, borough
ORDER BY kind, riders_2023 DESC;
