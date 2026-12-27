# 8. Data Exploration

## 8.3 Subway ridership and stations

We explored two subway files before cleaning them: hourly ridership (S4) and the list of stations (S5). The aim was to learn what one row means, what is missing, and whether the two files can be joined.

### 8.3.1 Size and structure

| | Subway ridership | Stations |
|---|---|---|
| Rows | 3,662,892 | 445 |
| Columns | 5 | 16 |
| Stations | 428 | 445 |
| Time detail | Every hour of 2023 with riders | None, a reference list |
| Place detail | Station ID only | Name, borough and coordinates |

A "station" here is a **station complex**. Connected stations with free transfers between them count as one, such as Times Sq-42 St and the Port Authority Bus Terminal.

The ridership file holds 1,147,147,510 riders. It covers the subway, two Staten Island Railway stations and the two stations of the Roosevelt Island tram.

### 8.3.2 Range of values

| Column | Lowest | Highest |
|---|---|---|
| Riders at one station in one hour | 1 | 20,055 |
| Transfers at one station in one hour | -9 | 2,425 |
| Riders at one station in the year | 52,362 (Broad Channel) | 42,711,831 (Times Sq-42 St) |

Two of these values needed attention. A transfer count cannot be negative, and a lowest value of **1** means that the file has no zeros at all.

### 8.3.3 What identifies a row

A station and an hour identify each ridership row, with no repeats. A station ID identifies each row in the station list. IDs must be read as text, because two of them are `TRAM1` and `TRAM2`.

### 8.3.4 Rows that are not there

The bus file has a row for every route and hour. The subway file does not. With 428 stations and 8,759 real hours, a complete file would have 3,748,852 rows, so **85,960 station-hours are missing**.

| Length of the gap | Station-hours |
|---|---|
| Up to 6 hours | 44,111 |
| 7 to 23 hours | 26,628 |
| 24 hours or more | 15,221 |

Only half of them (50.4%) fall between midnight and 05:00, so quiet nights are not the only reason. The longest gap lasts 106 hours.

### 8.3.5 Can the two files be joined?

| | Stations |
|---|---|
| In both files | 426 |
| Only in the ridership file | 2, the tram stations |
| Only in the station list | 19, all on Staten Island |

The two tram stations carry 2,943,565 riders, who would be lost in an ordinary join.

### 8.3.6 What exploration changed

| We assumed | The data showed |
|---|---|
| An hour with no riders has a zero | The row is left out |
| Every station with riders is in the station list | The two tram stations are not |
| Counts are never negative | Three transfer counts are |
