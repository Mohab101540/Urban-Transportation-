# 14. Entity Relationship Diagram

## 14.1 Diagram

![Entity relationship diagram of the project database](../outputs/database/er_diagram.png)

`python/draw_er_diagram.py` reads the tables, columns and keys from the MySQL database and draws them. The diagram therefore always matches the real schema. To save space, the 24 hour columns of the two share tables are drawn as one line.

## 14.2 How to read it

- **PK** marks the primary key and **FK** a foreign key. A column can be both.
- A **single bar** means one row, and a **crow's foot** means many.
- Blue tables describe things. Orange tables hold measurements, summaries, groups and links.

## 14.3 Main relationships

| Relationship | Type | Meaning |
|---|---|---|
| `bus_routes` to `bus_segments` | One to many | A route has many segments |
| `bus_stops` to `bus_segments` | One to many, twice | A segment has a first stop and a last stop |
| `bus_segments` to `bus_segment_speeds` | One to many | A segment has a speed for each month, weekday and hour |
| `calendar` to four measurement tables | One to many | Many measurements share a date |
| `bus_routes` to `bus_hourly_share` | One to one | A route has one daily pattern |
| `count_sites` to `bus_stops` | Many to many | A site can be near many stops, and a stop near many sites |

A many-to-many relationship cannot be stored with a single foreign key. `site_stop_links` solves this with one row for each pair, and it also stores the distance.

The bus, subway and traffic tables meet only through `calendar` and `site_stop_links`. This is correct: the sources share dates and places, but no common code.
