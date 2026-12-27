# 10. Data Cleaning and Preprocessing

## 10.3 Subway ridership and stations

This section covers subway ridership (S4) and stations (S5). The cleaning is done by `python/clean_subway.py`, following the same principles as section 10.1.1.

### 10.3.1 Summary

| | Rows before | Rows after | Columns before | Columns after |
|---|---|---|---|---|
| Subway ridership | 3,662,892 | 3,707,003 | 5 | 6 |
| Stations | 445 | 447 | 16 | 8 |

Both tables grew, because the main problem was missing rows. **The number of riders did not change.** Every added ridership row has zero riders.

### 10.3.2 Missing hours

**Problem.** The source leaves out hours without riders. If we ignored this, averages at quiet stations would be too high. If we filled every gap with zero, a closed station would look like an unpopular one.

**Decision.** We used the length of the gap to separate the two cases.

| Gap | Station-hours | Decision |
|---|---|---|
| Up to 6 hours | 44,111 | Filled with zero and marked `is_filled` |
| More than 6 hours | 41,849 | Left missing, because the station may have been closed |

A gap is filled completely or not at all. Filling the first six hours of a longer gap would be wrong, because those hours belong to the same possible closure. 02:00 on 12 March did not exist, so it is not filled and does not count towards a gap.

**Does the limit matter?** Six hours is our judgement, so we repeated the calculation with 3 and 12 hours.

| | 3 hours | **6 hours** | 12 hours |
|---|---|---|---|
| Station-hours filled | 31,882 | **44,111** | 57,290 |
| Sum of station weekday averages | 3,625,633 | **3,625,168** | 3,624,828 |
| The same, 00:00 to 04:59 only | 56,596 | **56,398** | 56,323 |
| Largest change at one station | +0.91% | - | -1.79% |
| Stations replaced in the top 20 | 0 | - | 0 |

The sum moves by about 0.01% and the 20 busiest stations stay the same. The results do not depend on the exact limit.

### 10.3.3 Negative transfers

Three rows have -1, -1 and -9 transfers. All are at Beach 67 St on 21 December, between 10:00 and 12:59.

We asked the portal for these hours split by fare type. Each negative value sits in one category, "OMNY - Full Fare", and the portal has no other negative transfers in 2023. This may be a correction entry, but the source does not explain it.

We set the three values to zero and left the riders unchanged. Total transfers rose by 11, which is exactly the amount removed.

### 10.3.4 Stations missing from the reference list

`TRAM1` and `TRAM2` have riders but are not in the station list. We took their names, borough and coordinates from the full-detail week and added them with `mode` = tram.

The 19 Staten Island stations without ridership were kept and marked `has_ridership` = false. Removing them would hide the fact that the source does not cover them.

### 10.3.5 Labels and columns

- **Boroughs:** codes were written in full, to match the bus data.
- **Station name:** we kept the display name, such as `77 St (6)`, because the short name is not unique.
- **Mode:** the team agreed on two values, subway and tram. The 21 Staten Island Railway stations count as subway, and their `routes` value is `SIR`.
- **Unused columns**, such as accessibility notes, were dropped.

### 10.3.6 Outliers

We tested the same standard rules as for bus speeds, and a rule that compares each hour with **the same station's median for that weekday and hour**. Hours that usually have fewer than 100 riders are not judged, because small counts can triple by chance.

| Rule | Rows flagged | Of these, at the 43 busiest stations | Unusually low values found |
|---|---|---|---|
| Z-score above 3 | 63,147 | 93% | 21 |
| IQR, 1.5 times | 334,883 | 58% | 297 |
| IQR, 3 times | 176,313 | 76% | 116 |
| **3 times from the station's own median (chosen)** | **25,202** | **10%** | **23,069** |

The standard rules mostly flag large stations at busy hours, which are not errors. The 43 stations are the busiest tenth.

Our rule finds 2,133 unusually high and 23,069 unusually low hours:

- **High:** the nine largest are all at 161 St-Yankee Stadium. On 12 August at 23:00 it had 15,308 riders, where about 110 is usual. Stadium events are a likely reason, but the data does not record them.
- **Low:** 47% fall on federal holidays. Christmas Day has the most.

These values look like real events, so we **kept all of them**. Removing them would change the average of any hour by at most 1.8% and would not change the 20 busiest stations.

### 10.3.7 Validation

All 13 automatic checks passed. The main ones are:

| Check | Before | After |
|---|---|---|
| Riders | 1,147,147,510 | 1,147,147,510 |
| Transfers | 49,756,862 | 49,756,873, after correcting 11 |
| Rows after adding 44,111 filled hours | 3,662,892 | 3,707,003 |
| Ridership IDs missing from the station table | 2 | 0 |
| Repeated keys in either table | - | 0 |

Running the full process twice produced identical files.

### 10.3.8 Remaining limitations

- Closures are inferred from missing rows. The data does not record them.
- 4,184 filled hours (9%) usually have at least 100 riders. They may be short closures and not quiet hours. They can be left out using `is_filled`.
- The data counts riders where they enter. It does not show where they leave or how full trains are.
