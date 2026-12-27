# 9. Data Quality Assessment

## 9.2 Express capacity and traffic counts

We used the same five measures as for the bus data. Section 10.2 explains how each problem was handled.

| Measure | Question | Express capacity | Traffic counts |
|---|---|---|---|
| Accuracy | Are the values right? | Good, with much weak evidence | Good, except one dead counter |
| Completeness | Is anything missing? | No empty cells | No empty cells, but some days are partial |
| Consistency | Do the values agree with each other? | Six routes have an unclear borough | Four segments have two volumes |
| Timeliness | Does it fit the period studied? | Six months of 2023 | A few days per site |
| Believability | Can we trust it? | High when many trips were measured | High for single sites, not for the city |

### 9.2.1 Accuracy

- 18,956 capacity rows (38%) rest on fewer than 3 measured trips. One unusual bus can decide such a value.
- One counting site, `115413-N`, reports zero vehicles on all 15 of its days. The counter may have failed, or the street may have been closed.

### 9.2.2 Completeness

- Neither dataset has an empty cell.
- In the traffic data, 828 of 844 site-days have all 96 intervals. The other 16 cover only part of a day.

### 9.2.3 Consistency

- Both datasets write directions as `NB` or `EB`, while the bus speed data writes `N` or `E`.
- The borough agrees with the bus speed data for 73 of the 79 express routes. The other six are "Other" in the speed data and Staten Island in the capacity data.
- Four segments have two traffic volumes for the same time.
- Two of those segments, on Sutter Avenue, contain the same two recordings.
- Four sites have counts for 02:00 on 12 March, an hour that did not exist because clocks moved forward.

### 9.2.4 Timeliness

Capacity covers April to September 2023, so it cannot describe winter. Most sites were counted between March and June, or in October and November, so we make no claims about seasons.

### 9.2.5 Believability

Both datasets come from the agencies that run the buses and streets. However, 127 segments cannot represent all of New York's streets. We use the traffic counts only to describe the places where they were made.

### 9.2.6 Conclusion

Both datasets are suitable for limited questions. Their main risk is **weak evidence that looks strong**: a full bus based on one trip, or a complete day from a counter that never counted anything.
