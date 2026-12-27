-- Q6: Are busy bus routes also slow?
-- Q7: Which express routes run fullest and emptiest, by hour and direction?
-- Owner: Youssef. Written for MySQL 8.0.
--
-- Tables: bus_route_profile, bus_segment_speeds, bus_segments, bus_routes, express_load, calendar
-- (columns are described in documentation/data_dictionary.md)
--
-- Rules for Q6
--   * Riders and speed are added up to one row per route BEFORE they are joined. Joining riders
--     straight to segments would count each rider once for every segment of the route.
--   * Speed = SUM(total_miles) / (SUM(total_minutes) / 60), never an average of speed_mph.
--   * Monday to Friday, including the 11 holidays, because the speed data cannot separate them.
--   * Routes are compared only with routes of the same type. Express buses use highways, so they
--     would look quick for the wrong reason.
--   * All segments of a route are used, as in bus_route_profile and v_d3_route_speed. Chart A of
--     dashboard 3 therefore shows the same values.
--
-- Rules for Q7
--   * Load = SUM(load_percentage * trips_measured) / SUM(trips_measured). A load from 50 buses
--     then counts more than a load from one bus.
--   * An hour needs 30 measured trips to be ranked. One bus can be full by chance.
--   * The two directions stay apart: a route can be full one way and empty the other way.
--   * The data covers April to September 2023 and 79 express routes only. The
--     source has two day types, Weekday and Weekend, and no label for holidays.
--   * Six routes have the borough 'Other' in bus_routes. The capacity data places them in
--     Staten Island, so they are shown there.


-- name: q6_1_busy_and_slow_routes
-- Question: Which routes carry many riders but run slowly?
-- How:      The first two CTEs make one row per route. ROW_NUMBER and COUNT then find the
--           median riders and median speed of each route type, because MySQL has no MEDIAN:
--           it is the middle row, or the average of the two middle rows. CASE compares every
--           route with the two medians of its own type.
-- Limits:   Route BX18 has no speed data and is left out. A slow bus is not proof of traffic,
--           because boarding many passengers also takes time.
-- Read it:  One row per route. "Busy and slow" routes have the most riders to gain from a
--           faster service.
-- Result:   102 of 346 routes are busy and slow: 74 Local, 16 Express, 7 Limited and 5 SBS.
--           The one with the most riders is M15+, with 20,145 riders a day at 7.69 mph.
WITH riders AS (
    SELECT route_id,
           SUM(riders) / (SELECT COUNT(*) FROM calendar WHERE day_number <= 5) AS riders_per_day
    FROM bus_route_profile
    WHERE day_number <= 5
    GROUP BY route_id
),
speeds AS (
    SELECT g.route_id, SUM(s.total_miles) / (SUM(s.total_minutes) / 60) AS speed_mph
    FROM bus_segment_speeds AS s
    INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
    WHERE s.day_number <= 5
    GROUP BY g.route_id
),
routes AS (
    SELECT r.route_id, r.borough, r.primary_route_type AS route_type,
           d.riders_per_day, v.speed_mph,
           ROW_NUMBER() OVER (PARTITION BY r.primary_route_type
                              ORDER BY d.riders_per_day, r.route_id) AS rider_place,
           ROW_NUMBER() OVER (PARTITION BY r.primary_route_type
                              ORDER BY v.speed_mph, r.route_id) AS speed_place,
           COUNT(*) OVER (PARTITION BY r.primary_route_type) AS routes_in_type
    FROM bus_routes AS r
    INNER JOIN riders AS d ON d.route_id = r.route_id
    INNER JOIN speeds AS v ON v.route_id = r.route_id
),
medians AS (
    SELECT route_type,
           AVG(CASE WHEN rider_place IN (FLOOR((routes_in_type + 1) / 2), CEIL((routes_in_type + 1) / 2))
                    THEN riders_per_day END) AS median_riders,
           AVG(CASE WHEN speed_place IN (FLOOR((routes_in_type + 1) / 2), CEIL((routes_in_type + 1) / 2))
                    THEN speed_mph END) AS median_speed
    FROM routes
    GROUP BY route_type
)
SELECT t.route_id, t.borough, t.route_type,
       ROUND(t.riders_per_day) AS riders_per_day,
       ROUND(t.speed_mph, 2) AS speed_mph,
       ROUND(m.median_riders) AS median_riders_of_type,
       ROUND(m.median_speed, 2) AS median_speed_of_type,
       CASE WHEN t.riders_per_day > m.median_riders AND t.speed_mph < m.median_speed THEN 'Busy and slow'
            WHEN t.riders_per_day > m.median_riders THEN 'Busy and quick'
            WHEN t.speed_mph < m.median_speed THEN 'Quiet and slow'
            ELSE 'Quiet and quick' END AS quadrant
FROM routes AS t
INNER JOIN medians AS m ON m.route_type = t.route_type
ORDER BY t.route_type, t.riders_per_day DESC, t.route_id;


-- name: q6_2_busy_against_quiet
-- Question: In each route type, are the busier routes slower than the quieter ones?
-- How:      NTILE(2) splits the routes of each type into a quieter and a busier half. The
--           speed of each half adds up distance and time over all its routes.
-- Limits:   Limited and SBS have only about 20 routes each, so one route can move the result.
-- Read it:  One row per route type. A negative difference means the busier half is slower.
-- Result:   The busier half is slower for Limited (-34.8%), Local (-16.6%) and SBS (-15.5%), but
--           not for Express (+7.8%).
WITH riders AS (
    SELECT route_id, SUM(riders) AS riders
    FROM bus_route_profile
    WHERE day_number <= 5
    GROUP BY route_id
),
speeds AS (
    SELECT g.route_id, SUM(s.total_miles) AS miles, SUM(s.total_minutes) AS minutes
    FROM bus_segment_speeds AS s
    INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
    WHERE s.day_number <= 5
    GROUP BY g.route_id
),
halves AS (
    SELECT r.primary_route_type AS route_type, v.miles, v.minutes,
           NTILE(2) OVER (PARTITION BY r.primary_route_type
                          ORDER BY d.riders, r.route_id) AS half
    FROM bus_routes AS r
    INNER JOIN riders AS d ON d.route_id = r.route_id
    INNER JOIN speeds AS v ON v.route_id = r.route_id
),
compared AS (
    SELECT route_type, COUNT(*) AS routes,
           SUM(CASE WHEN half = 1 THEN miles END) / (SUM(CASE WHEN half = 1 THEN minutes END) / 60) AS quieter_mph,
           SUM(CASE WHEN half = 2 THEN miles END) / (SUM(CASE WHEN half = 2 THEN minutes END) / 60) AS busier_mph
    FROM halves
    GROUP BY route_type
)
SELECT route_type, routes,
       ROUND(quieter_mph, 2) AS quieter_half_mph,
       ROUND(busier_mph, 2) AS busier_half_mph,
       ROUND(100 * (busier_mph / quieter_mph - 1), 1) AS percent_difference
FROM compared
ORDER BY route_type;


-- name: q6_3_busy_hours
-- Question: Are buses slower in the hours when they carry more riders?
-- How:      Riders and speed are each added up by route type and hour, and then joined.
-- Limits:   Local, Limited and SBS routes only. Express buses run mostly at peak times, so
--           their mix of routes changes from hour to hour.
-- Read it:  One row per route type and hour. Hours with many riders and a low speed are the
--           ones where a delay affects the most people.
-- Result:   The busiest hour is not the slowest. Local routes carry most riders at 07:00
--           (7.31 mph) and are slowest at 15:00 (6.35 mph), their fifth busiest hour.
WITH riders AS (
    SELECT r.primary_route_type AS route_type, p.hour,
           SUM(p.riders) / (SELECT COUNT(*) FROM calendar WHERE day_number <= 5) AS riders_per_day
    FROM bus_route_profile AS p
    INNER JOIN bus_routes AS r ON r.route_id = p.route_id
    WHERE p.day_number <= 5 AND r.primary_route_type <> 'Express'
    GROUP BY r.primary_route_type, p.hour
),
speeds AS (
    SELECT r.primary_route_type AS route_type, s.hour,
           SUM(s.total_miles) / (SUM(s.total_minutes) / 60) AS speed_mph
    FROM bus_segment_speeds AS s
    INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
    INNER JOIN bus_routes   AS r ON r.route_id = g.route_id
    WHERE s.day_number <= 5 AND r.primary_route_type <> 'Express'
    GROUP BY r.primary_route_type, s.hour
)
SELECT d.route_type, d.hour,
       ROUND(d.riders_per_day) AS riders_per_day,
       ROUND(v.speed_mph, 2) AS speed_mph,
       RANK() OVER (PARTITION BY d.route_type ORDER BY d.riders_per_day DESC) AS busiest_place,
       RANK() OVER (PARTITION BY d.route_type ORDER BY v.speed_mph) AS slowest_place
FROM riders AS d
INNER JOIN speeds AS v ON v.route_type = d.route_type AND v.hour = d.hour
ORDER BY d.route_type, d.hour;


-- name: q7_1_fullest_and_emptiest_routes
-- Question: Which express routes are fullest and emptiest over the whole weekday?
-- How:      GROUP BY adds up the weighted loads of each route and direction. Two RANK()
--           functions order the same rows from the full end and from the empty end.
-- Limits:   This is an average over the day. A route with a low average can still be full in
--           one hour, which q7_2 shows.
-- Read it:  One row per route and direction. fullest_place 1 is the fullest.
-- Result:   SIM24 northbound is fullest (55.7%) and BXM4 southbound is emptiest (13.9%). Eight
--           of the ten emptiest are eastbound routes from Queens.
WITH loads AS (
    SELECT route_id, direction,
           SUM(load_percentage * trips_measured) / SUM(trips_measured) AS avg_load,
           SUM(trips_measured) AS trips_measured,
           COUNT(DISTINCT week_start_key) AS weeks
    FROM express_load
    WHERE day_type = 'Weekday'
    GROUP BY route_id, direction
)
SELECT RANK() OVER (ORDER BY e.avg_load DESC) AS fullest_place,
       RANK() OVER (ORDER BY e.avg_load) AS emptiest_place,
       e.route_id, e.direction,
       CASE WHEN r.borough = 'Other' THEN 'Staten Island' ELSE r.borough END AS borough,
       ROUND(100 * e.avg_load, 1) AS load_percent,
       e.trips_measured, e.weeks
FROM loads AS e
INNER JOIN bus_routes AS r ON r.route_id = e.route_id
ORDER BY fullest_place, e.route_id, e.direction;


-- name: q7_2_fullest_and_emptiest_hour
-- Question: At what weekday hour is each route and direction fullest, and when is it emptiest?
-- How:      HAVING keeps hours with at least 30 measured trips. ROW_NUMBER orders the hours of
--           each route and direction twice, and CASE puts both first places on one row. If two
--           hours tie, the earlier one is used.
-- Limits:   The load is an average of many buses, so single buses can be fuller than this.
-- Read it:  One row per route and direction, the fullest hour first. Hour 7 is 07:00 to 07:59.
-- Result:   SIM8 southbound at 13:00 is fullest (82.4%, but only 99 trips). Only 5 of 158 route
--           directions reach 70% in their fullest hour.
WITH hourly AS (
    SELECT route_id, direction, hour,
           SUM(load_percentage * trips_measured) / SUM(trips_measured) AS avg_load,
           SUM(trips_measured) AS trips
    FROM express_load
    WHERE day_type = 'Weekday'
    GROUP BY route_id, direction, hour
    HAVING SUM(trips_measured) >= 30
),
ordered AS (
    SELECT route_id, direction, hour, avg_load, trips,
           ROW_NUMBER() OVER (PARTITION BY route_id, direction ORDER BY avg_load DESC, hour) AS full_place,
           ROW_NUMBER() OVER (PARTITION BY route_id, direction ORDER BY avg_load, hour) AS empty_place
    FROM hourly
)
SELECT route_id, direction,
       MAX(CASE WHEN full_place = 1 THEN hour END) AS fullest_hour,
       ROUND(100 * MAX(CASE WHEN full_place = 1 THEN avg_load END), 1) AS fullest_percent,
       MAX(CASE WHEN full_place = 1 THEN trips END) AS fullest_trips,
       MAX(CASE WHEN empty_place = 1 THEN hour END) AS emptiest_hour,
       ROUND(100 * MAX(CASE WHEN empty_place = 1 THEN avg_load END), 1) AS emptiest_percent,
       MAX(CASE WHEN empty_place = 1 THEN trips END) AS emptiest_trips,
       COUNT(*) AS hours_compared
FROM ordered
GROUP BY route_id, direction
ORDER BY fullest_percent DESC, route_id, direction;


-- name: q7_3_load_by_hour
-- Question: How does the load of all express buses change through the day?
-- How:      GROUP BY day type and hour, weighted by trips.
-- Limits:   Only 29 of the 79 routes have weekend data, so the two day types do not describe
--           the same routes. Both directions are mixed, which hides that one is fuller (q7_4).
-- Read it:  One row per day type and hour.
-- Result:   Weekday buses are fullest at 05:00 (46.4%) and again at 15:00 (40.9%). Between
--           05:00 and 15:00 the load is lowest at 10:00 (26.1%).
SELECT day_type, hour,
       ROUND(100 * SUM(load_percentage * trips_measured) / SUM(trips_measured), 1) AS load_percent,
       SUM(trips_measured) AS trips_measured,
       COUNT(DISTINCT route_id) AS routes
FROM express_load
GROUP BY day_type, hour
ORDER BY day_type, hour;


-- name: q7_4_load_by_direction
-- Question: Is one direction fuller in the morning and the other in the afternoon?
-- How:      Hours are grouped into the two peaks. The loads are then added up by borough and
--           direction, because the way to Manhattan differs: S from the Bronx, W from Queens
--           and N from Staten Island. Brooklyn has two pairs, N/S and E/W.
-- Limits:   Direction is the label of the source. It does not say where passengers get off.
-- Read it:  One row per borough, direction and peak. A missing row means that almost no
--           measured bus ran that way in that peak.
-- Result:   In the Bronx, Queens and Brooklyn the direction towards Manhattan is fuller in the
--           morning and the opposite one in the afternoon. In Staten Island both are used.
WITH peaks AS (
    SELECT CASE WHEN r.borough = 'Other' THEN 'Staten Island' ELSE r.borough END AS home_borough,
           e.direction, e.route_id,
           CASE WHEN e.hour IN (7, 8) THEN 'AM' ELSE 'PM' END AS peak,
           e.load_percentage * e.trips_measured AS load_times_trips, e.trips_measured
    FROM express_load AS e
    INNER JOIN bus_routes AS r ON r.route_id = e.route_id
    WHERE e.day_type = 'Weekday' AND (e.hour IN (7, 8) OR e.hour BETWEEN 14 AND 18)
)
SELECT home_borough, direction, peak,
       COUNT(DISTINCT route_id) AS routes,
       ROUND(100 * SUM(load_times_trips) / SUM(trips_measured), 1) AS load_percent,
       SUM(trips_measured) AS trips_measured
FROM peaks
GROUP BY home_borough, direction, peak
HAVING SUM(trips_measured) >= 30
ORDER BY home_borough, peak, direction;
