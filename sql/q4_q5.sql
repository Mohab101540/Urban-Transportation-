-- Q4: Where and when are buses slowest?
-- Q5: How much speed is lost at peak times?
-- Owner: Mohab. Written for MySQL 8.0.
--
-- Tables: bus_segment_speeds, bus_segments, bus_routes, bus_stops
-- (columns are described in documentation/data_dictionary.md)
--
-- Rules used in every query
--   * Speed = SUM(total_miles) / (SUM(total_minutes) / 60). Averaging speed_mph would
--     give a street with 5 buses the same weight as one with 5,000.
--   * Weekdays only (day_number 1 to 5). The speed data cannot separate holidays.
--   * School routes are left out: they run only around school hours, so they would
--     change the mix of routes from hour to hour.
--   * Borough is the route's home borough. A Brooklyn route may enter Queens.
--   * Two segments of route Q60 are left out. Their stops have no published name or
--     location, and their speed is identical in every row, so it is probably filler.
--   * Outliers stay in. They change hourly averages by 0.07 mph at most.


-- name: q4_1_speed_by_borough_and_period
-- Question: Which boroughs are slowest, and at what time of day?
-- How:      CASE groups hours into the project's time periods, then GROUP BY adds
--           distance and time before dividing.
-- Limits:   Express routes are left out. They use highways and run mostly at peak times,
--           so they would make peak hours look faster than they are.
-- Read it:  One row per borough and period. Lower mph means slower buses.
WITH labelled AS (
    SELECT r.borough,
           CASE WHEN s.hour <= 4  THEN '1 Night'
                WHEN s.hour <= 6  THEN '2 Early'
                WHEN s.hour <= 8  THEN '3 AM peak'
                WHEN s.hour <= 13 THEN '4 Midday'
                WHEN s.hour <= 18 THEN '5 PM peak'
                ELSE '6 Evening' END AS time_period,
           s.trips, s.total_miles, s.total_minutes
    FROM bus_segment_speeds AS s
    INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
    INNER JOIN bus_routes   AS r ON r.route_id = g.route_id
    WHERE s.day_number <= 5
      AND g.route_type NOT IN ('Express', 'School', 'School Limited')
        AND NOT EXISTS (SELECT 1 FROM bus_stops AS x WHERE x.stop_id IN (g.from_stop_id, g.to_stop_id) AND NOT x.has_location)
)
SELECT borough, time_period,
       SUM(trips) AS segment_trips,
       ROUND(SUM(total_miles) / (SUM(total_minutes) / 60), 2) AS speed_mph
FROM labelled
GROUP BY borough, time_period
ORDER BY borough, time_period;


-- name: q4_2_slowest_hour
-- Question: At what hour does each street segment reach its slowest speed?
-- How:      The first CTE finds each segment's speed per hour. ROW_NUMBER() then orders
--           the hours inside each segment, and the final step counts first places. If two
--           hours tie, the earlier one is used.
-- Why:      A citywide average mixes different streets at different hours. Here every
--           segment is compared only with itself.
-- Limits:   Hours need 50 trips, and segments need 12 such hours.
-- Read it:  One row per hour, with the number and share of segments slowest then.
WITH hourly AS (
    SELECT s.segment_id, s.hour,
           SUM(s.total_miles) / (SUM(s.total_minutes) / 60) AS speed_mph
    FROM bus_segment_speeds AS s
    INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
    WHERE s.day_number <= 5
      AND g.route_type NOT IN ('School', 'School Limited')
        AND NOT EXISTS (SELECT 1 FROM bus_stops AS x WHERE x.stop_id IN (g.from_stop_id, g.to_stop_id) AND NOT x.has_location)
    GROUP BY s.segment_id, s.hour
    HAVING SUM(s.trips) >= 50
),
ranked AS (
    SELECT segment_id, hour,
           ROW_NUMBER() OVER (PARTITION BY segment_id
                              ORDER BY ROUND(speed_mph, 4), hour) AS slow_place,
           COUNT(*) OVER (PARTITION BY segment_id) AS hours_served
    FROM hourly
)
SELECT hour,
       COUNT(*) AS segments,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS percent_of_segments
FROM ranked
WHERE slow_place = 1 AND hours_served >= 12
GROUP BY hour
ORDER BY hour;


-- name: q4_3_slowest_stop_pairs
-- Question: Which stretches of street are slowest?
-- How:      Rows from every route between the same two stops are added together, then
--           RANK() orders the stretches from slowest to fastest.
-- Why:      Ranked for the whole city. The data gives a route's home borough, not the
--           stop's, so Queens routes on Manhattan streets would be listed under Queens.
-- Limits:   At least 0.25 miles, because shorter stretches mostly measure time spent
--           standing at stops, and at least 2,500 trips (about 10 per weekday).
-- Read it:  place 1 is the slowest stretch. example_route is one of the routes using it.
WITH pairs AS (
    SELECT g.from_stop_id, g.to_stop_id,
           MIN(g.route_id) AS example_route,
           COUNT(DISTINCT g.route_id) AS routes,
           SUM(s.trips) AS trips,
           SUM(s.total_miles) / SUM(s.trips) AS miles,
           SUM(s.total_miles) / (SUM(s.total_minutes) / 60) AS speed_mph
    FROM bus_segment_speeds AS s
    INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
    WHERE s.day_number <= 5
      AND g.route_type NOT IN ('School', 'School Limited')
        AND NOT EXISTS (SELECT 1 FROM bus_stops AS x WHERE x.stop_id IN (g.from_stop_id, g.to_stop_id) AND NOT x.has_location)
    GROUP BY g.from_stop_id, g.to_stop_id
    HAVING SUM(s.trips) >= 2500
       AND SUM(s.total_miles) / SUM(s.trips) >= 0.25
)
SELECT RANK() OVER (ORDER BY p.speed_mph) AS place,
       p.from_stop_id, p.to_stop_id,
       a.stop_name AS from_stop,
       b.stop_name AS to_stop,
       p.example_route, p.routes, p.trips,
       ROUND(p.miles, 2) AS miles, ROUND(p.speed_mph, 2) AS speed_mph
FROM pairs AS p
INNER JOIN bus_stops AS a ON a.stop_id = p.from_stop_id
INNER JOIN bus_stops AS b ON b.stop_id = p.to_stop_id
ORDER BY place, p.from_stop_id, p.to_stop_id
LIMIT 20;

-- Q5 method
--   Baseline:  each segment's own speed from 21:00 to 23:59, when streets are quieter.
--              It is not free-flow speed, so the loss is likely to be understated.
--   Lost time: actual peak minutes minus the minutes the same trips would have taken
--              at the baseline speed. It is negative where the peak was faster.
--   Limits:    250 trips in both the peak and the late evening (about 1 per weekday).
--              Segments without late buses cannot be measured, including most express
--              and rush-hour routes.


-- name: q5_1_loss_by_borough
-- Question: How much slower are buses in each peak than in the late evening?
-- How:      Conditional SUMs put both peaks and the baseline on one row per segment.
--           UNION ALL then turns the two peaks into rows, so one GROUP BY covers both.
-- Read it:  percent_speed_lost is the drop from the baseline. bus_hours_lost is for
--           all weekdays of 2023.
WITH periods AS (
    SELECT s.segment_id,
           SUM(CASE WHEN s.hour IN (7, 8) THEN s.trips ELSE 0 END) AS am_trips,
           SUM(CASE WHEN s.hour IN (7, 8) THEN s.total_miles ELSE 0 END) AS am_miles,
           SUM(CASE WHEN s.hour IN (7, 8) THEN s.total_minutes ELSE 0 END) AS am_minutes,
           SUM(CASE WHEN s.hour BETWEEN 14 AND 18 THEN s.trips ELSE 0 END) AS pm_trips,
           SUM(CASE WHEN s.hour BETWEEN 14 AND 18 THEN s.total_miles ELSE 0 END) AS pm_miles,
           SUM(CASE WHEN s.hour BETWEEN 14 AND 18 THEN s.total_minutes ELSE 0 END) AS pm_minutes,
           SUM(CASE WHEN s.hour >= 21 THEN s.trips ELSE 0 END) AS late_trips,
           SUM(CASE WHEN s.hour >= 21 THEN s.total_miles ELSE 0 END) AS late_miles,
           SUM(CASE WHEN s.hour >= 21 THEN s.total_minutes ELSE 0 END) AS late_minutes
    FROM bus_segment_speeds AS s
    WHERE s.day_number <= 5
    GROUP BY s.segment_id
),
peaks AS (
    SELECT segment_id, 'AM peak' AS peak, am_trips AS trips, am_miles AS miles,
           am_minutes AS minutes, am_miles * late_minutes / late_miles AS baseline_minutes
    FROM periods WHERE am_trips >= 250 AND late_trips >= 250
    UNION ALL
    SELECT segment_id, 'PM peak', pm_trips, pm_miles,
           pm_minutes, pm_miles * late_minutes / late_miles
    FROM periods WHERE pm_trips >= 250 AND late_trips >= 250
)
SELECT r.borough, p.peak,
       COUNT(*) AS segments,
       ROUND(SUM(p.miles) / (SUM(p.baseline_minutes) / 60), 2) AS baseline_mph,
       ROUND(SUM(p.miles) / (SUM(p.minutes) / 60), 2) AS peak_mph,
       ROUND(100 * (1 - SUM(p.baseline_minutes) / SUM(p.minutes)), 1) AS percent_speed_lost,
       ROUND(SUM(p.minutes - p.baseline_minutes) / 60, 0) AS bus_hours_lost
FROM peaks AS p
INNER JOIN bus_segments AS g ON g.segment_id = p.segment_id
INNER JOIN bus_routes   AS r ON r.route_id = g.route_id
WHERE g.route_type NOT IN ('School', 'School Limited')
  AND NOT EXISTS (SELECT 1 FROM bus_stops AS x
                  WHERE x.stop_id IN (g.from_stop_id, g.to_stop_id) AND NOT x.has_location)
GROUP BY r.borough, p.peak
ORDER BY r.borough, p.peak;


-- name: q5_2_worst_segments
-- Question: On which segments do peak hours cost the most bus time?
-- How:      The same baseline, with both peaks together, ranked by total hours lost.
-- Why:      Percent alone would favour streets with few buses. Total hours show where
--           a fix would help the most trips.
-- Read it:  minutes_lost_per_trip is the delay on one trip over that segment.
WITH periods AS (
    SELECT s.segment_id,
           SUM(CASE WHEN s.hour IN (7, 8, 14, 15, 16, 17, 18) THEN s.trips ELSE 0 END) AS peak_trips,
           SUM(CASE WHEN s.hour IN (7, 8, 14, 15, 16, 17, 18) THEN s.total_miles ELSE 0 END) AS peak_miles,
           SUM(CASE WHEN s.hour IN (7, 8, 14, 15, 16, 17, 18) THEN s.total_minutes ELSE 0 END) AS peak_minutes,
           SUM(CASE WHEN s.hour >= 21 THEN s.trips ELSE 0 END) AS late_trips,
           SUM(CASE WHEN s.hour >= 21 THEN s.total_miles ELSE 0 END) AS late_miles,
           SUM(CASE WHEN s.hour >= 21 THEN s.total_minutes ELSE 0 END) AS late_minutes
    FROM bus_segment_speeds AS s
    WHERE s.day_number <= 5
    GROUP BY s.segment_id
    HAVING peak_trips >= 250 AND late_trips >= 250
),
losses AS (
    SELECT periods.*,
           peak_minutes - peak_miles * late_minutes / late_miles AS minutes_lost
    FROM periods
)
SELECT RANK() OVER (ORDER BY l.minutes_lost DESC) AS place,
       g.segment_id, g.route_id, r.borough, g.route_type, g.direction,
       a.stop_name AS from_stop,
       b.stop_name AS to_stop,
       ROUND(g.miles, 2) AS miles, l.peak_trips,
       ROUND(l.late_miles / (l.late_minutes / 60), 2) AS baseline_mph,
       ROUND(l.peak_miles / (l.peak_minutes / 60), 2) AS peak_mph,
       ROUND(100 * l.minutes_lost / l.peak_minutes, 1) AS percent_speed_lost,
       ROUND(l.minutes_lost / l.peak_trips, 1) AS minutes_lost_per_trip,
       ROUND(l.minutes_lost / 60, 0) AS bus_hours_lost
FROM losses AS l
INNER JOIN bus_segments AS g ON g.segment_id = l.segment_id
INNER JOIN bus_routes   AS r ON r.route_id = g.route_id
INNER JOIN bus_stops    AS a ON a.stop_id = g.from_stop_id
INNER JOIN bus_stops    AS b ON b.stop_id = g.to_stop_id
WHERE g.route_type NOT IN ('School', 'School Limited')
  AND NOT EXISTS (SELECT 1 FROM bus_stops AS x
                  WHERE x.stop_id IN (g.from_stop_id, g.to_stop_id) AND NOT x.has_location)
ORDER BY place, g.segment_id
LIMIT 20;


-- name: q5_3_how_common
-- Question: Is the loss spread over the network, or limited to a few streets?
-- How:      CASE sorts segments into bands by percent of speed lost. A window SUM over
--           the grouped rows gives each band's share.
-- Read it:  Compare percent_of_segments with percent_of_hours_lost.
WITH periods AS (
    SELECT s.segment_id,
           SUM(CASE WHEN s.hour IN (7, 8, 14, 15, 16, 17, 18) THEN s.trips ELSE 0 END) AS peak_trips,
           SUM(CASE WHEN s.hour IN (7, 8, 14, 15, 16, 17, 18) THEN s.total_miles ELSE 0 END) AS peak_miles,
           SUM(CASE WHEN s.hour IN (7, 8, 14, 15, 16, 17, 18) THEN s.total_minutes ELSE 0 END) AS peak_minutes,
           SUM(CASE WHEN s.hour >= 21 THEN s.trips ELSE 0 END) AS late_trips,
           SUM(CASE WHEN s.hour >= 21 THEN s.total_miles ELSE 0 END) AS late_miles,
           SUM(CASE WHEN s.hour >= 21 THEN s.total_minutes ELSE 0 END) AS late_minutes
    FROM bus_segment_speeds AS s
    INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
    WHERE s.day_number <= 5
      AND g.route_type NOT IN ('School', 'School Limited')
        AND NOT EXISTS (SELECT 1 FROM bus_stops AS x WHERE x.stop_id IN (g.from_stop_id, g.to_stop_id) AND NOT x.has_location)
    GROUP BY s.segment_id
    HAVING peak_trips >= 250 AND late_trips >= 250
),
losses AS (
    SELECT segment_id,
           peak_minutes - peak_miles * late_minutes / late_miles AS minutes_lost,
           peak_minutes
    FROM periods
),
banded AS (
    SELECT CASE WHEN minutes_lost <= 0 THEN '1 No loss'
                WHEN minutes_lost / peak_minutes < 0.10 THEN '2 Under 10%'
                WHEN minutes_lost / peak_minutes < 0.20 THEN '3 10% to 20%'
                WHEN minutes_lost / peak_minutes < 0.30 THEN '4 20% to 30%'
                ELSE '5 30% or more' END AS speed_lost,
           minutes_lost
    FROM losses
)
SELECT speed_lost,
       COUNT(*) AS segments,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS percent_of_segments,
       ROUND(SUM(minutes_lost) / 60, 0) AS bus_hours_lost,
       ROUND(100.0 * SUM(minutes_lost) / SUM(SUM(minutes_lost)) OVER (), 1) AS percent_of_hours_lost
FROM banded
GROUP BY speed_lost
ORDER BY speed_lost;
