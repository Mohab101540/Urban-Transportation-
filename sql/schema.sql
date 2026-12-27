-- Database schema for MySQL 8.0. One table per table in documentation/data_dictionary.md.
-- Owner: Youssef. python/load_database.py runs this file and then loads the data.
--
-- Rules used in every table
--   * The primary key is what makes one row unique, so a repeated row is rejected.
--   * Foreign keys reject a row whose route, stop, station, site or date does not exist.
--   * CHECK rejects impossible values, such as hour 24 or negative riders.
--   * Whole numbers are signed on purpose. In MySQL, 3 - 5 on UNSIGNED columns is an error.
--   * Totals are DOUBLE, so they match the Python files. Loads are DECIMAL, which is exact.
--   * Running this file again deletes and rebuilds these 17 tables.

-- Child tables are dropped first, because parents cannot go while a child points to them.
DROP TABLE IF EXISTS bus_clusters;
DROP TABLE IF EXISTS station_clusters;
DROP TABLE IF EXISTS site_stop_links;
DROP TABLE IF EXISTS traffic_counts;
DROP TABLE IF EXISTS express_load;
DROP TABLE IF EXISTS station_hourly_share;
DROP TABLE IF EXISTS subway_ridership;
DROP TABLE IF EXISTS bus_hourly_share;
DROP TABLE IF EXISTS bus_route_profile;
DROP TABLE IF EXISTS bus_ridership;
DROP TABLE IF EXISTS bus_segment_speeds;
DROP TABLE IF EXISTS bus_segments;
DROP TABLE IF EXISTS count_sites;
DROP TABLE IF EXISTS station_complexes;
DROP TABLE IF EXISTS bus_stops;
DROP TABLE IF EXISTS bus_routes;
DROP TABLE IF EXISTS calendar;


-- ---------- Reference tables: one row per date, route, stop, station or site ----------

CREATE TABLE calendar (
    date DATE NOT NULL,
    date_key INT NOT NULL,
    month TINYINT NOT NULL,
    day_of_week VARCHAR(9) NOT NULL,
    day_number TINYINT NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    is_federal_holiday BOOLEAN NOT NULL,
    day_type VARCHAR(7) NOT NULL,
    PRIMARY KEY (date_key),
    CONSTRAINT uq_calendar_date UNIQUE (date),
    CONSTRAINT ck_calendar_month CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT ck_calendar_day CHECK (day_number BETWEEN 1 AND 7),
    CONSTRAINT ck_calendar_type CHECK (day_type IN ('Weekday', 'Weekend', 'Holiday'))
);

-- BX18 has riders but no speed data, so its type and borough are 'Unknown'
-- and its share and list of types are empty.
CREATE TABLE bus_routes (
    route_id VARCHAR(10) NOT NULL,
    primary_route_type VARCHAR(20) NOT NULL,
    primary_type_share DOUBLE NULL,
    route_types VARCHAR(60) NULL,
    borough VARCHAR(20) NOT NULL,
    riders_2023 INT NOT NULL,
    PRIMARY KEY (route_id),
    CONSTRAINT ck_routes_share CHECK (primary_type_share BETWEEN 0 AND 1),
    CONSTRAINT ck_routes_riders CHECK (riders_2023 >= 0)
);

CREATE TABLE bus_stops (
    stop_id INT NOT NULL,
    stop_name VARCHAR(100) NULL,
    latitude DECIMAL(9, 6) NULL,
    longitude DECIMAL(9, 6) NULL,
    has_location BOOLEAN NOT NULL,
    PRIMARY KEY (stop_id),
    CONSTRAINT ck_stops_location CHECK (
        has_location = (latitude IS NOT NULL AND longitude IS NOT NULL))
);

CREATE TABLE station_complexes (
    complex_id VARCHAR(10) NOT NULL,
    name VARCHAR(100) NOT NULL,
    borough VARCHAR(20) NOT NULL,
    latitude DECIMAL(9, 6) NOT NULL,
    longitude DECIMAL(9, 6) NOT NULL,
    routes VARCHAR(60) NOT NULL,
    mode VARCHAR(10) NOT NULL,
    has_ridership BOOLEAN NOT NULL,
    PRIMARY KEY (complex_id),
    CONSTRAINT uq_stations_name UNIQUE (name),
    CONSTRAINT ck_stations_mode CHECK (mode IN ('subway', 'tram'))
);

CREATE TABLE count_sites (
    site_id VARCHAR(12) NOT NULL,
    segment_id_dot INT NOT NULL,
    direction CHAR(1) NOT NULL,
    street VARCHAR(60) NOT NULL,
    from_street VARCHAR(60) NOT NULL,
    to_street VARCHAR(60) NOT NULL,
    borough VARCHAR(20) NOT NULL,
    latitude DECIMAL(9, 6) NOT NULL,
    longitude DECIMAL(9, 6) NOT NULL,
    PRIMARY KEY (site_id),
    CONSTRAINT uq_sites_segment UNIQUE (segment_id_dot, direction),
    CONSTRAINT ck_sites_direction CHECK (direction IN ('N', 'S', 'E', 'W'))
);

CREATE TABLE bus_segments (
    segment_id INT NOT NULL,
    route_id VARCHAR(10) NOT NULL,
    direction CHAR(1) NOT NULL,
    route_type VARCHAR(20) NOT NULL,
    from_stop_id INT NOT NULL,
    to_stop_id INT NOT NULL,
    miles DOUBLE NOT NULL,
    PRIMARY KEY (segment_id),
    CONSTRAINT uq_segments UNIQUE (route_id, direction, route_type, from_stop_id, to_stop_id),
    CONSTRAINT fk_segments_route FOREIGN KEY (route_id) REFERENCES bus_routes (route_id),
    CONSTRAINT fk_segments_from FOREIGN KEY (from_stop_id) REFERENCES bus_stops (stop_id),
    CONSTRAINT fk_segments_to FOREIGN KEY (to_stop_id) REFERENCES bus_stops (stop_id),
    CONSTRAINT ck_segments_direction CHECK (direction IN ('N', 'S', 'E', 'W')),
    CONSTRAINT ck_segments_miles CHECK (miles > 0)
);


-- ---------- Measurements ----------

-- There is no date here: a row is an average for one month, weekday and hour.
CREATE TABLE bus_segment_speeds (
    segment_id INT NOT NULL,
    month TINYINT NOT NULL,
    day_number TINYINT NOT NULL,
    hour TINYINT NOT NULL,
    trips INT NOT NULL,
    total_miles DOUBLE NOT NULL,
    total_minutes DOUBLE NOT NULL,
    speed_mph DOUBLE NOT NULL,
    source_rows TINYINT NOT NULL,
    is_low_sample BOOLEAN NOT NULL,
    is_outlier BOOLEAN NOT NULL,
    is_speed_mismatch BOOLEAN NOT NULL,
    PRIMARY KEY (segment_id, month, day_number, hour),
    CONSTRAINT fk_speeds_segment FOREIGN KEY (segment_id) REFERENCES bus_segments (segment_id),
    CONSTRAINT ck_speeds_month CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT ck_speeds_day CHECK (day_number BETWEEN 1 AND 7),
    CONSTRAINT ck_speeds_hour CHECK (hour BETWEEN 0 AND 23),
    CONSTRAINT ck_speeds_values CHECK (trips > 0 AND total_miles > 0 AND total_minutes > 0)
);

CREATE TABLE bus_ridership (
    route_id VARCHAR(10) NOT NULL,
    date_key INT NOT NULL,
    hour TINYINT NOT NULL,
    ridership INT NOT NULL,
    transfers INT NOT NULL,
    service_status VARCHAR(30) NOT NULL,
    PRIMARY KEY (route_id, date_key, hour),
    INDEX ix_ridership_date (date_key),
    CONSTRAINT fk_ridership_route FOREIGN KEY (route_id) REFERENCES bus_routes (route_id),
    CONSTRAINT fk_ridership_date FOREIGN KEY (date_key) REFERENCES calendar (date_key),
    CONSTRAINT ck_ridership_hour CHECK (hour BETWEEN 0 AND 23),
    CONSTRAINT ck_ridership_values CHECK (ridership >= 0 AND transfers >= 0),
    CONSTRAINT ck_ridership_status CHECK (service_status IN
        ('served', 'no_riders', 'no_service_seen', 'riders_without_speed_data'))
);

-- Ridership and speed already joined at the same level. speed_mph is empty without speed data.
CREATE TABLE bus_route_profile (
    route_id VARCHAR(10) NOT NULL,
    month TINYINT NOT NULL,
    day_number TINYINT NOT NULL,
    hour TINYINT NOT NULL,
    days TINYINT NOT NULL,
    riders INT NOT NULL,
    riders_per_day DOUBLE NOT NULL,
    speed_mph DOUBLE NULL,
    time_period VARCHAR(10) NOT NULL,
    PRIMARY KEY (route_id, month, day_number, hour),
    CONSTRAINT fk_profile_route FOREIGN KEY (route_id) REFERENCES bus_routes (route_id),
    CONSTRAINT ck_profile_month CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT ck_profile_day CHECK (day_number BETWEEN 1 AND 7),
    CONSTRAINT ck_profile_hour CHECK (hour BETWEEN 0 AND 23),
    CONSTRAINT ck_profile_values CHECK (days > 0 AND riders >= 0 AND speed_mph > 0),
    CONSTRAINT ck_profile_period CHECK (time_period IN
        ('Night', 'Early', 'AM peak', 'Midday', 'PM peak', 'Evening'))
);

-- Each row's 24 shares add to 1.
CREATE TABLE bus_hourly_share (
    route_id VARCHAR(10) NOT NULL,
    weekday_riders_per_day DOUBLE NOT NULL,
    hour_0 DOUBLE NOT NULL,
    hour_1 DOUBLE NOT NULL,
    hour_2 DOUBLE NOT NULL,
    hour_3 DOUBLE NOT NULL,
    hour_4 DOUBLE NOT NULL,
    hour_5 DOUBLE NOT NULL,
    hour_6 DOUBLE NOT NULL,
    hour_7 DOUBLE NOT NULL,
    hour_8 DOUBLE NOT NULL,
    hour_9 DOUBLE NOT NULL,
    hour_10 DOUBLE NOT NULL,
    hour_11 DOUBLE NOT NULL,
    hour_12 DOUBLE NOT NULL,
    hour_13 DOUBLE NOT NULL,
    hour_14 DOUBLE NOT NULL,
    hour_15 DOUBLE NOT NULL,
    hour_16 DOUBLE NOT NULL,
    hour_17 DOUBLE NOT NULL,
    hour_18 DOUBLE NOT NULL,
    hour_19 DOUBLE NOT NULL,
    hour_20 DOUBLE NOT NULL,
    hour_21 DOUBLE NOT NULL,
    hour_22 DOUBLE NOT NULL,
    hour_23 DOUBLE NOT NULL,
    PRIMARY KEY (route_id),
    CONSTRAINT fk_bus_share_route FOREIGN KEY (route_id) REFERENCES bus_routes (route_id)
);

CREATE TABLE subway_ridership (
    complex_id VARCHAR(10) NOT NULL,
    date_key INT NOT NULL,
    hour TINYINT NOT NULL,
    ridership INT NOT NULL,
    transfers INT NOT NULL,
    is_filled BOOLEAN NOT NULL,
    PRIMARY KEY (complex_id, date_key, hour),
    INDEX ix_subway_date (date_key),
    CONSTRAINT fk_subway_station FOREIGN KEY (complex_id) REFERENCES station_complexes (complex_id),
    CONSTRAINT fk_subway_date FOREIGN KEY (date_key) REFERENCES calendar (date_key),
    CONSTRAINT ck_subway_hour CHECK (hour BETWEEN 0 AND 23),
    CONSTRAINT ck_subway_values CHECK (ridership >= 0 AND transfers >= 0)
);

-- Each row's 24 shares add to 1.
CREATE TABLE station_hourly_share (
    complex_id VARCHAR(10) NOT NULL,
    weekday_riders_per_day DOUBLE NOT NULL,
    hour_0 DOUBLE NOT NULL,
    hour_1 DOUBLE NOT NULL,
    hour_2 DOUBLE NOT NULL,
    hour_3 DOUBLE NOT NULL,
    hour_4 DOUBLE NOT NULL,
    hour_5 DOUBLE NOT NULL,
    hour_6 DOUBLE NOT NULL,
    hour_7 DOUBLE NOT NULL,
    hour_8 DOUBLE NOT NULL,
    hour_9 DOUBLE NOT NULL,
    hour_10 DOUBLE NOT NULL,
    hour_11 DOUBLE NOT NULL,
    hour_12 DOUBLE NOT NULL,
    hour_13 DOUBLE NOT NULL,
    hour_14 DOUBLE NOT NULL,
    hour_15 DOUBLE NOT NULL,
    hour_16 DOUBLE NOT NULL,
    hour_17 DOUBLE NOT NULL,
    hour_18 DOUBLE NOT NULL,
    hour_19 DOUBLE NOT NULL,
    hour_20 DOUBLE NOT NULL,
    hour_21 DOUBLE NOT NULL,
    hour_22 DOUBLE NOT NULL,
    hour_23 DOUBLE NOT NULL,
    PRIMARY KEY (complex_id),
    CONSTRAINT fk_station_share FOREIGN KEY (complex_id) REFERENCES station_complexes (complex_id)
);

-- week_start_key is the Monday that starts the week. Always weight by trips_measured.
CREATE TABLE express_load (
    route_id VARCHAR(10) NOT NULL,
    direction CHAR(1) NOT NULL,
    week_start_key INT NOT NULL,
    day_type VARCHAR(7) NOT NULL,
    hour TINYINT NOT NULL,
    load_percentage DECIMAL(3, 2) NOT NULL,
    trips_measured SMALLINT NOT NULL,
    is_low_sample BOOLEAN NOT NULL,
    PRIMARY KEY (route_id, direction, week_start_key, day_type, hour),
    INDEX ix_load_week (week_start_key),
    CONSTRAINT fk_load_route FOREIGN KEY (route_id) REFERENCES bus_routes (route_id),
    CONSTRAINT fk_load_week FOREIGN KEY (week_start_key) REFERENCES calendar (date_key),
    CONSTRAINT ck_load_direction CHECK (direction IN ('N', 'S', 'E', 'W')),
    CONSTRAINT ck_load_type CHECK (day_type IN ('Weekday', 'Weekend')),
    CONSTRAINT ck_load_hour CHECK (hour BETWEEN 0 AND 23),
    CONSTRAINT ck_load_values CHECK (load_percentage BETWEEN 0 AND 1 AND trips_measured > 0),
    CONSTRAINT ck_load_sample CHECK (is_low_sample = (trips_measured < 3))
);

-- series is part of the key because four street segments had two recorders at once.
CREATE TABLE traffic_counts (
    site_id VARCHAR(12) NOT NULL,
    series TINYINT NOT NULL,
    date_key INT NOT NULL,
    hour TINYINT NOT NULL,
    minute TINYINT NOT NULL,
    volume INT NOT NULL,
    is_paired_series BOOLEAN NOT NULL,
    is_complete_day BOOLEAN NOT NULL,
    is_all_zero_day BOOLEAN NOT NULL,
    PRIMARY KEY (site_id, series, date_key, hour, minute),
    INDEX ix_counts_date (date_key),
    CONSTRAINT fk_counts_site FOREIGN KEY (site_id) REFERENCES count_sites (site_id),
    CONSTRAINT fk_counts_date FOREIGN KEY (date_key) REFERENCES calendar (date_key),
    CONSTRAINT ck_counts_series CHECK (series IN (1, 2)),
    CONSTRAINT ck_counts_time CHECK (hour BETWEEN 0 AND 23 AND minute IN (0, 15, 30, 45)),
    CONSTRAINT ck_counts_volume CHECK (volume >= 0)
);

-- Joins two reference tables: one site can be near many stops, and one stop near many sites.
CREATE TABLE site_stop_links (
    site_id VARCHAR(12) NOT NULL,
    stop_id INT NOT NULL,
    distance_m DECIMAL(4, 1) NOT NULL,
    PRIMARY KEY (site_id, stop_id),
    INDEX ix_links_stop (stop_id),
    CONSTRAINT fk_links_site FOREIGN KEY (site_id) REFERENCES count_sites (site_id),
    CONSTRAINT fk_links_stop FOREIGN KEY (stop_id) REFERENCES bus_stops (stop_id),
    CONSTRAINT ck_links_distance CHECK (distance_m BETWEEN 0 AND 250)
);


-- ---------- Results of the clustering (Q8), made by python/cluster_patterns.py ----------
-- Only the group is stored. Names, boroughs and riders are already in the tables above.
-- Small routes and stations have no group, so use LEFT JOIN to keep them.

CREATE TABLE bus_clusters (
    route_id VARCHAR(10) NOT NULL,
    cluster VARCHAR(20) NOT NULL,
    PRIMARY KEY (route_id),
    CONSTRAINT fk_bus_cluster_route FOREIGN KEY (route_id) REFERENCES bus_routes (route_id)
);

CREATE TABLE station_clusters (
    complex_id VARCHAR(10) NOT NULL,
    cluster VARCHAR(20) NOT NULL,
    PRIMARY KEY (complex_id),
    CONSTRAINT fk_station_cluster FOREIGN KEY (complex_id) REFERENCES station_complexes (complex_id)
);
