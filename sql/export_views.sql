-- Export views for the three Tableau dashboards
-- Owner: Vincent. Written for MySQL 8.0.
--
-- Tableau Public cannot connect to MySQL. python/run_q1_q3.py therefore saves each view as a
-- CSV file in data/processed/tableau/, and the dashboards read those files.
--
-- Tables: every table in documentation/data_dictionary.md except the traffic tables, and
--         bus_clusters and station_clusters (outputs/eda/q8_bus_clusters.csv and
--         q8_station_clusters.csv). The two views that need the clusters come last.
--
-- Rules used in every view
--   * A view holds sums, not averages, wherever Tableau has to combine rows. An average of
--     averages would be wrong. The Tableau formula is given in the comment.
--   * The views are small, because Tableau Public has to load them.
--   * Route type applies to buses only. A normal Tableau filter on Local would also remove
--     every subway row. On dashboard 1, use a parameter and keep the rows where
--     [mode] = "Subway" OR [route_type] = the chosen type.
--   * Q9 (dashboard 2) needs no view. Counting sites are matched with bus segments in Python,
--     and Tableau reads the result, outputs/eda/q9_hours.csv.


-- name: v_d1_hourly
-- For:      Dashboard 1, heatmap of riders by hour and day of the week (Q1).
-- One row:  Mode, borough, route type, day of the week and hour.
-- How:      riders is the total of all dates. days is how many dates had that hour, counted
--           for the whole city, so it is the same in every row of one day and hour.
-- Tableau:  SUM([riders]) / MAX([days]). SUM([days]) would count the same dates once for
--           every borough. The formula is right for one day and one hour at a time.
-- Limits:   No federal holidays and no trams. Subway rows have the route type 'Subway'.
CREATE OR REPLACE VIEW v_d1_hourly AS
WITH dates AS (
    SELECT c.day_number, r.hour, COUNT(DISTINCT r.date_key) AS days
    FROM bus_ridership AS r
    INNER JOIN calendar AS c ON c.date_key = r.date_key
    WHERE NOT c.is_federal_holiday
    GROUP BY c.day_number, r.hour
),
rides AS (
    SELECT 'Bus' AS mode, b.borough, b.primary_route_type AS route_type,
           c.day_number, c.day_of_week, r.hour, SUM(r.ridership) AS riders
    FROM bus_ridership AS r
    INNER JOIN calendar   AS c ON c.date_key = r.date_key
    INNER JOIN bus_routes AS b ON b.route_id = r.route_id
    WHERE NOT c.is_federal_holiday
    GROUP BY b.borough, b.primary_route_type, c.day_number, c.day_of_week, r.hour
    UNION ALL
    SELECT 'Subway', s.borough, 'Subway',
           c.day_number, c.day_of_week, r.hour, SUM(r.ridership)
    FROM subway_ridership AS r
    INNER JOIN calendar          AS c ON c.date_key = r.date_key
    INNER JOIN station_complexes AS s ON s.complex_id = r.complex_id
    WHERE NOT c.is_federal_holiday AND s.mode = 'subway'
    GROUP BY s.borough, c.day_number, c.day_of_week, r.hour
)
SELECT t.mode, t.borough, t.route_type, t.day_number, t.day_of_week, t.hour,
       t.riders, d.days
FROM rides AS t
INNER JOIN dates AS d ON d.day_number = t.day_number AND d.hour = t.hour;


-- name: v_d1_daily
-- For:      Dashboard 1, trend through the year (Q2) and the KPIs for riders.
-- One row:  Date, mode, borough and route type.
-- Tableau:  SUM([riders]) / COUNTD([date]) gives riders per day. Filter day_type to Weekday
--           to repeat query q2_1.
-- Limits:   No trams. The KPI for subway riders must come from this view and not from
--           v_d1_stations, which includes the two tram stations.
CREATE OR REPLACE VIEW v_d1_daily AS
SELECT CAST(c.date AS DATE) AS date, c.month, c.day_type, 'Bus' AS mode, b.borough,
       b.primary_route_type AS route_type, SUM(r.ridership) AS riders
FROM bus_ridership AS r
INNER JOIN calendar   AS c ON c.date_key = r.date_key
INNER JOIN bus_routes AS b ON b.route_id = r.route_id
GROUP BY c.date, c.month, c.day_type, b.borough, b.primary_route_type
UNION ALL
SELECT CAST(c.date AS DATE), c.month, c.day_type, 'Subway', s.borough,
       'Subway', SUM(r.ridership)
FROM subway_ridership AS r
INNER JOIN calendar          AS c ON c.date_key = r.date_key
INNER JOIN station_complexes AS s ON s.complex_id = r.complex_id
WHERE s.mode = 'subway'
GROUP BY c.date, c.month, c.day_type, s.borough;


-- name: v_d1_routes
-- For:      Dashboard 1, busiest bus routes (Q3).
-- One row:  Bus route.
-- Tableau:  Let Tableau rank the routes after the filters. A place stored here would be the
--           place in the whole city, which is wrong inside one borough.
CREATE OR REPLACE VIEW v_d1_routes AS
SELECT b.route_id, b.borough, b.primary_route_type AS route_type,
       SUM(r.ridership) AS riders_2023,
       ROUND(SUM(CASE WHEN c.day_type = 'Weekday' THEN r.ridership ELSE 0 END)
             / (SELECT COUNT(*) FROM calendar WHERE day_type = 'Weekday'), 1)
           AS weekday_riders_per_day,
       ROUND(SUM(CASE WHEN c.day_type = 'Weekend' THEN r.ridership ELSE 0 END)
             / (SELECT COUNT(*) FROM calendar WHERE day_type = 'Weekend'), 1)
           AS weekend_riders_per_day
FROM bus_ridership AS r
INNER JOIN calendar   AS c ON c.date_key = r.date_key
INNER JOIN bus_routes AS b ON b.route_id = r.route_id
GROUP BY b.route_id, b.borough, b.primary_route_type;


-- name: v_d1_stations
-- For:      Dashboard 1, busiest stations and the station map (Q3).
-- One row:  Station, including the two tram stations.
-- How:      LEFT JOIN keeps the 19 Staten Island stations without data, with empty riders, so
--           the map can show them in grey and not hide them.
-- Limits:   Includes trams, so the total is higher than in v_d1_daily.
CREATE OR REPLACE VIEW v_d1_stations AS
WITH totals AS (
    SELECT r.complex_id, SUM(r.ridership) AS riders,
           SUM(CASE WHEN c.day_type = 'Weekday' THEN r.ridership ELSE 0 END) AS weekday_riders,
           SUM(CASE WHEN c.day_type = 'Weekend' THEN r.ridership ELSE 0 END) AS weekend_riders
    FROM subway_ridership AS r
    INNER JOIN calendar AS c ON c.date_key = r.date_key
    GROUP BY r.complex_id
)
SELECT s.complex_id, s.name, s.borough, s.routes, s.mode, s.latitude, s.longitude,
       t.riders AS riders_2023,
       ROUND(t.weekday_riders / (SELECT COUNT(*) FROM calendar WHERE day_type = 'Weekday'), 1)
           AS weekday_riders_per_day,
       ROUND(t.weekend_riders / (SELECT COUNT(*) FROM calendar WHERE day_type = 'Weekend'), 1)
           AS weekend_riders_per_day
FROM station_complexes AS s
LEFT JOIN totals AS t ON t.complex_id = s.complex_id;


-- name: v_d2_speed
-- For:      Dashboard 2, bus speed by borough and time of day (Q4).
-- One row:  Borough, route type and hour, Monday to Friday.
-- Tableau:  Bus speed (mph) = SUM([total_miles]) / (SUM([total_minutes]) / 60)
-- Limits:   The same rules as sql/q4_q5.sql: no school routes, and not the two Q60 segments
--           with doubtful speeds. Query q4_1 also leaves out Express, so filter Express out
--           to get the same numbers. route_type is the type of the segment, and not the
--           main type of the route as on dashboard 1.
CREATE OR REPLACE VIEW v_d2_speed AS
SELECT r.borough, g.route_type, s.hour,
       CASE WHEN s.hour <= 4  THEN '1 Night'
            WHEN s.hour <= 6  THEN '2 Early'
            WHEN s.hour <= 8  THEN '3 AM peak'
            WHEN s.hour <= 13 THEN '4 Midday'
            WHEN s.hour <= 18 THEN '5 PM peak'
            ELSE '6 Evening' END AS time_period,
       SUM(s.trips) AS segment_trips,
       ROUND(SUM(s.total_miles), 3) AS total_miles,
       ROUND(SUM(s.total_minutes), 3) AS total_minutes
FROM bus_segment_speeds AS s
INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
INNER JOIN bus_routes   AS r ON r.route_id = g.route_id
WHERE s.day_number <= 5
  AND g.route_type NOT IN ('School', 'School Limited')
  AND NOT EXISTS (SELECT 1 FROM bus_stops AS x
                  WHERE x.stop_id IN (g.from_stop_id, g.to_stop_id) AND NOT x.has_location)
GROUP BY r.borough, g.route_type, s.hour;


-- name: v_d2_segments
-- For:      Dashboard 2, speed lost at peak times and the map of worst segments (Q5).
-- One row:  Bus segment with at least 250 peak trips and 250 late-evening trips.
-- How:      The method of sql/q4_q5.sql. baseline_minutes is the time the peak trips would
--           have taken at the segment's own speed from 21:00 to 23:59. The am and pm columns
--           are empty if that peak alone has fewer than 250 trips.
-- Tableau:  Percent of speed lost = 1 - SUM([baseline_minutes]) / SUM([peak_minutes])
--           Bus-hours lost        = SUM([peak_minutes] - [baseline_minutes]) / 60
--           For one peak, use the am or the pm columns in the same way. For the morning,
--           SUM([am_minutes] - [am_baseline_minutes]) skips the empty rows by itself.
-- Limits:   The late evening is not free-flowing traffic, and slow buses do not prove traffic.
CREATE OR REPLACE VIEW v_d2_segments AS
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
)
SELECT g.segment_id, g.route_id, r.borough, g.route_type, g.direction,
       a.stop_name AS from_stop, a.latitude AS from_latitude, a.longitude AS from_longitude,
       b.stop_name AS to_stop, b.latitude AS to_latitude, b.longitude AS to_longitude,
       p.am_trips + p.pm_trips AS peak_trips,
       ROUND(p.am_miles + p.pm_miles, 3) AS peak_miles,
       ROUND(p.am_minutes + p.pm_minutes, 3) AS peak_minutes,
       ROUND((p.am_miles + p.pm_miles) * p.late_minutes / p.late_miles, 3) AS baseline_minutes,
       ROUND(CASE WHEN p.am_trips >= 250 THEN p.am_minutes END, 3) AS am_minutes,
       ROUND(CASE WHEN p.am_trips >= 250 THEN p.am_miles * p.late_minutes / p.late_miles END, 3)
           AS am_baseline_minutes,
       ROUND(CASE WHEN p.pm_trips >= 250 THEN p.pm_minutes END, 3) AS pm_minutes,
       ROUND(CASE WHEN p.pm_trips >= 250 THEN p.pm_miles * p.late_minutes / p.late_miles END, 3)
           AS pm_baseline_minutes
FROM periods AS p
INNER JOIN bus_segments AS g ON g.segment_id = p.segment_id
INNER JOIN bus_routes   AS r ON r.route_id = g.route_id
INNER JOIN bus_stops    AS a ON a.stop_id = g.from_stop_id
INNER JOIN bus_stops    AS b ON b.stop_id = g.to_stop_id
WHERE p.am_trips + p.pm_trips >= 250 AND p.late_trips >= 250
  AND g.route_type NOT IN ('School', 'School Limited')
  AND a.has_location AND b.has_location;


-- name: v_d3_route_speed
-- For:      Dashboard 3, chart A: are busy routes also slow? (Q6)
-- One row:  Bus route and time period, Monday to Friday including holidays, because the speed
--           data cannot separate them.
-- How:      Distance and time are added up for each route and period before the riders are
--           joined. Joining first would repeat the riders once for every segment.
-- Tableau:  Bus speed (mph) = SUM([total_miles]) / (SUM([total_minutes]) / 60)
--           Riders per day  = SUM([riders_per_day])
-- Limits:   All segments of the route are used, as in bus_route_profile. LEFT JOIN keeps
--           periods with riders but no speed data, so their distance is empty.
CREATE OR REPLACE VIEW v_d3_route_speed AS
WITH riders AS (
    SELECT route_id, time_period, SUM(riders) AS riders
    FROM bus_route_profile
    WHERE day_number <= 5
    GROUP BY route_id, time_period
),
periods AS (
    SELECT DISTINCT hour, time_period FROM bus_route_profile
),
speeds AS (
    SELECT g.route_id, p.time_period,
           SUM(s.total_miles) AS total_miles, SUM(s.total_minutes) AS total_minutes
    FROM bus_segment_speeds AS s
    INNER JOIN bus_segments AS g ON g.segment_id = s.segment_id
    INNER JOIN periods      AS p ON p.hour = s.hour
    WHERE s.day_number <= 5
    GROUP BY g.route_id, p.time_period
)
SELECT t.route_id, b.borough, b.primary_route_type, t.time_period,
       ROUND(t.riders / (SELECT COUNT(*) FROM calendar WHERE day_number <= 5), 3)
           AS riders_per_day,
       ROUND(v.total_miles, 3) AS total_miles,
       ROUND(v.total_minutes, 3) AS total_minutes
FROM riders AS t
INNER JOIN bus_routes AS b ON b.route_id = t.route_id
LEFT JOIN speeds      AS v ON v.route_id = t.route_id AND v.time_period = t.time_period;


-- name: v_d3_express_load
-- For:      Dashboard 3, chart B: how full do express buses get? (Q7)
-- One row:  Express route, direction, day type and hour, April to September 2023.
-- How:      Each load is multiplied by the number of measured trips before adding up, so a
--           load from 50 buses counts more than a load from one.
-- Tableau:  Express load = SUM([load_times_trips]) / SUM([trips_measured])
-- Limits:   Hide cells with fewer than 30 measured trips. The six routes with borough 'Other'
--           are Staten Island routes in the capacity data; Youssef decides how to show them.
CREATE OR REPLACE VIEW v_d3_express_load AS
SELECT e.route_id, b.borough, e.direction, e.day_type, e.hour,
       ROUND(SUM(e.load_percentage * e.trips_measured), 4) AS load_times_trips,
       SUM(e.trips_measured) AS trips_measured
FROM express_load AS e
INNER JOIN bus_routes AS b ON b.route_id = e.route_id
GROUP BY e.route_id, b.borough, e.direction, e.day_type, e.hour;


-- name: v_d3_group_hours
-- For:      Dashboard 3, chart C: which daily patterns exist? (Q8)
-- One row:  Kind of place, cluster and hour.
-- How:      The share tables have one column for each hour. CROSS JOIN repeats every place for
--           24 hours, and CASE picks the column of that hour. AVG then gives every place the
--           same weight, as in python/cluster_patterns.py.
-- Read it:  share is the part of a place's weekday riders in that hour. It adds up to 1.
-- Needs:    bus_clusters and station_clusters.
CREATE OR REPLACE VIEW v_d3_group_hours AS
WITH shares AS (
    SELECT 'Bus routes' AS kind, k.cluster, h.*
    FROM bus_hourly_share AS h
    INNER JOIN bus_clusters AS k ON k.route_id = h.route_id
    UNION ALL
    SELECT 'Stations', k.cluster, h.*
    FROM station_hourly_share AS h
    INNER JOIN station_clusters AS k ON k.complex_id = h.complex_id
),
hours AS (
    SELECT DISTINCT hour FROM bus_route_profile
)
SELECT s.kind, s.cluster, t.hour,
       ROUND(AVG(CASE t.hour
           WHEN 0 THEN s.hour_0 WHEN 1 THEN s.hour_1 WHEN 2 THEN s.hour_2 WHEN 3 THEN s.hour_3
           WHEN 4 THEN s.hour_4 WHEN 5 THEN s.hour_5 WHEN 6 THEN s.hour_6 WHEN 7 THEN s.hour_7
           WHEN 8 THEN s.hour_8 WHEN 9 THEN s.hour_9 WHEN 10 THEN s.hour_10
           WHEN 11 THEN s.hour_11 WHEN 12 THEN s.hour_12 WHEN 13 THEN s.hour_13
           WHEN 14 THEN s.hour_14 WHEN 15 THEN s.hour_15 WHEN 16 THEN s.hour_16
           WHEN 17 THEN s.hour_17 WHEN 18 THEN s.hour_18 WHEN 19 THEN s.hour_19
           WHEN 20 THEN s.hour_20 WHEN 21 THEN s.hour_21 WHEN 22 THEN s.hour_22
           WHEN 23 THEN s.hour_23 END), 6) AS share,
       COUNT(*) AS places
FROM shares AS s
CROSS JOIN hours AS t
GROUP BY s.kind, s.cluster, t.hour;


-- name: v_d3_places
-- For:      Dashboard 3, chart D: where are the station groups? (Q8) It also gives the group
--           of a route in the tooltip of chart A.
-- One row:  Bus route or station that has a cluster.
-- Tableau:  Filter kind to Stations for the map. Bus routes have no location.
-- Limits:   For stations, weekday_riders_per_day is a typical weekday: it averages only the
--           hours that have data. v_d1_stations divides by all weekdays, so a station that was
--           closed for a time is lower there. The gap is above 1% at two stations: 4.7% at
--           Norwood-205 St and 2.0% at 57 St (M). Call it "typical weekday" in the tooltip.
-- Needs:    bus_clusters and station_clusters.
CREATE OR REPLACE VIEW v_d3_places AS
SELECT 'Bus routes' AS kind, k.route_id AS place_id, k.route_id AS name, k.cluster, b.borough,
       h.weekday_riders_per_day, NULL AS latitude, NULL AS longitude
FROM bus_clusters AS k
INNER JOIN bus_routes       AS b ON b.route_id = k.route_id
INNER JOIN bus_hourly_share AS h ON h.route_id = k.route_id
UNION ALL
SELECT 'Stations', k.complex_id, s.name, k.cluster, s.borough,
       h.weekday_riders_per_day, s.latitude, s.longitude
FROM station_clusters AS k
INNER JOIN station_complexes    AS s ON s.complex_id = k.complex_id
INNER JOIN station_hourly_share AS h ON h.complex_id = k.complex_id;
