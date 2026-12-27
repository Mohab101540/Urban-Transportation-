# 8. Data Exploration

## 8.2 Express capacity and traffic counts

We explored both raw files with `python/explore_data.py` before cleaning them. We wanted to know what one row means, what identifies it, and how far each dataset can be trusted.

### 8.2.1 Size and structure

| | Express capacity | Traffic counts |
|---|---|---|
| Rows | 49,336 | 85,106 |
| Columns | 8 | 14 |
| Places | 79 express routes | 127 street segments |
| Time covered | 26 weeks, April to September 2023 | Selected days in 2023 |
| One row is | A route, direction, week, day type and hour | A segment, direction and 15 minutes |

The capacity data has only two day types, Weekday and Weekend. The traffic data is a sample: a typical segment was counted for 5 days, not for the whole year.

### 8.2.2 Range of values

| Column | Lowest | Highest |
|---|---|---|
| Average load | 2% | 100% |
| Measured trips behind one load | 1 | 56 |
| Vehicles in 15 minutes | 0 | 1,698 |

Load is the average share of a bus's 55 seats that are taken. A load of 100% looked like the most interesting value, so we checked it first. All 12 rows at 100% rest on only 1 or 2 measured trips.

### 8.2.3 What identifies a row

In the capacity data, the route, direction, week, day type and hour identify each row, with no repeats.

In the traffic data, the segment, direction and time were not enough. 4,767 times appear twice, all on four segments. **Every pair has two different volumes**, so these are not simple duplicates. Section 10.2.4 explains what they are.

One segment, `41425`, also has a different location for each direction. We therefore treat each segment and direction as its own counting site, which gives 150 sites.

### 8.2.4 Can the datasets be joined?

- **Capacity:** all 79 routes exist in both bus datasets.
- **Traffic counts:** there is no shared code. The only link to buses is location, and the locations are in feet, not in latitude and longitude. Section 11.2.3 explains the conversion.
