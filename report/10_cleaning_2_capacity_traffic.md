# 10. Data Cleaning and Preprocessing

## 10.2 Express capacity and traffic counts

This section covers express bus capacity (S3) and traffic counts (S6). The cleaning is done by `python/clean_capacity_traffic.py` and follows the same principles as section 10.1.1.

### 10.2.1 Summary

| | Rows before | Rows after | Columns before | Columns after |
|---|---|---|---|---|
| Express capacity | 49,336 | 49,336 | 8 | 8 |
| Traffic counts | 85,106 | 85,106 | 14 | 9 |

We removed no rows. Every problem was solved with a label, a conversion or a better way of grouping.

### 10.2.2 Loads based on few trips

A load measured on one bus should not count as much as a load measured on fifty. We flagged 18,956 rows with fewer than 3 measured trips, and we weight every average by trips.

The flagged rows are 38% of the rows but only 9% of the trips. They were kept, because weighting already limits their effect.

### 10.2.3 Loads of 100%

12 rows show a load of exactly 100%. It would be easy to report them as full buses. However, each one rests on 1 or 2 trips, so we do not. Without the flagged rows, the highest load is 99%.

### 10.2.4 Two recorders at one site

Four segments have two volumes for the same 15 minutes, at 4,767 times. Deleting one of each pair would be the usual way to handle duplicates. It would also be wrong, because the volumes always differ. They come from two recorders.

The file does not say which recorder a row belongs to. Its order is no help either: the first row of a pair is sometimes one recorder and sometimes the other. We found a pattern in how the file is stored. Each recorder's data is cut into chunks, and each chunk starts just after the last chunk from the same recorder ended. Following the chunks rebuilds both recorders.

![Two recorders on 3 Avenue Bridge after separation](../outputs/eda/traffic_paired_series.png)

On 3 Avenue Bridge, one recorder averages 344 vehicles per 15 minutes and the other 86. Before separation, the two seemed to move in opposite ways (correlation -0.50). After it, they move together (0.71). The first result was only an effect of mixing the recorders.

We also found that the two Sutter Avenue segments contain **the same two recordings**, identical at all 1,139 times they share. This supports our method, because the two sites were separated independently and gave the same result. Adding these segments together would count vehicles twice.

All 10,143 rows of the four segments were kept and flagged. They are left out of question Q9, because we do not know what each recorder measured.

### 10.2.5 Incomplete days and a dead counter

A daily pattern needs whole days. We flagged 2,834 rows from days without all 96 intervals.

This check alone was not enough. Site `115413-N` reports zero vehicles for 15 days, and 14 of these days are complete. We gave them a separate flag. Otherwise the analysis would have treated a dead counter as an empty street.

### 10.2.6 Clock changes

Clocks skipped 02:00 on 12 March. The bus data had only zeros for this hour, so those rows were removed. Four traffic sites have real vehicles in it, probably because the recorders did not change their clocks. We kept these 16 rows.

If a clock was never changed, its later times are an hour off until the recorder was taken away. Four more sites have the same problem on 5 November, when clocks moved back. We kept these 22 days, but left them out of question Q9.

### 10.2.7 Validation

All 16 automatic checks passed. The main ones are:

| Check | Before | After |
|---|---|---|
| Measured express trips | 290,645 | 290,645 |
| Vehicles counted | 13,366,856 | 13,366,856 |
| Load times trips | 105,580 | 105,580 |
| Repeated keys in either table | - | 0 |

Eleven further tests check the rules on small examples with known answers.

### 10.2.8 Remaining limitations

- We do not know why four segments have two recorders. Two lanes or two directions are possible.
- Separating the recorders depends on the order of rows in the published file. The script stops if a chunk could belong to both.
- Load is an average over an hour, so a full bus can hide among emptier ones.
