# Dashboard 3: demand and capacity, step by step

Owners: Vincent and Youssef. It answers Q6, Q7 and Q8. Written for **Tableau Public 2026.3**.

**The message:** a route can be busy, slow or full, and these are three different problems.

![The finished dashboard](../tableau/dashboard3.png)

This is a picture of the real dashboard, built in Tableau Public 2026.3. Vincent's steps (1, 4 and 7 to 11) were corrected while building on 29 December 2026. Steps 5 and 6 are the plan for Youssef's two charts, which are already in the workbook. The file is `tableau/transportation_dashboard.twbx`. The first plan, drawn with Python, is [here](dashboard3_preview.png).

**Build dashboard 1 first.** Its [guide](dashboard1_steps.md) explains the basic clicks once. This file replaces the earlier layout proposal.

**Never press Ctrl + S.** In Tableau Public it publishes the workbook on the internet. Use **File > Save**.

## Who built what

A `.twbx` file cannot be merged by Git, so only one of us edits it at a time. Say so in the group before you start.

1. **Youssef** connected `Busy routes` and `Express load`, made their fields and the two parameters, and built `Busy and slow` and `Seats by hour` (steps 1 to 3, 5 and 6).
2. **Vincent** connected `Patterns` and `Places`, and built the four numbers, the daily patterns, the map and the page (steps 1, 3, 4 and 7 to 11).

## Why it is built this way

| Decision | Reason |
|---|---|
| Routes are compared only with their own type | Express buses use highways. In one chart with local buses, they would look quick for the wrong reason |
| The two median lines never move | They use all routes of the type. If they followed the borough filter, the chart would no longer agree with query `q6_1` |
| Blue marks the busy and slow routes only | They are the answer to Q6. The chart shows one type at a time, so a colour for each type is not needed |
| The list shows the fullest **or** the emptiest buses | Q7 asks for both |
| Hours with fewer than 30 measured trips are blank | One bus can be full by chance. The Q7 queries use the same rule |
| The colours always run from 0% to 100% | An automatic scale would make half-empty buses look full |
| Only weekdays in the list | Only 29 of the 79 routes have weekend data |
| The daily patterns do not follow the filters | The groups were made for the whole city |

## Questions to expect

- **Are busy routes slower?** Partly. 102 of 346 routes are busy and slow, which is 29%. By chance alone it would be about a quarter. The link is moderate for local routes, and express routes do not show it.
- **Why does the number say 102, but the chart shows fewer blue dots?** The number counts all four types. The chart shows one type: 74 Local, 16 Express, 7 Limited or 5 SBS.
- **How reliable is 82%?** It comes from 99 measured trips. With a minimum of 100 trips, `SIM1C` southbound would be first with 75.9%. Only 5 of 158 route directions reach 70%.
- **Which route is emptiest?** It depends on the measure. By the fullest hour it is `QM12` eastbound, which never passes 17%. By the average of the whole weekday it is `BXM4` southbound, with 13.9%.
- **Why are most Evening stations in Manhattan?** 80 of the 101 are there. This fits people going home from work, but the data does not show why people travel.

## Step 1. Connect four more files

Open `tableau\transportation_dashboard.twbx`. For each file, use **Data > New Data Source > Text file**. All are in `data\processed\tableau\`. Do not join them.

| File | Name it | Drag to Text to check | Must show |
|---|---|---|---|
| `v_d3_route_speed.csv` | `Busy routes` | Riders Per Day | 1,255,387 |
| `v_d3_express_load.csv` | `Express load` | Trips Measured | 290,645 |
| `v_d3_group_hours.csv` | `Patterns` | Share | 5.00, one for each group |
| `v_d3_places.csv` | `Places` | The count of the file | 739 |

If these files are missing, run `python\run_q1_q3.py` first. If a number field is listed above the line in the Data pane, right-click it and choose **Convert to Measure** first. Use one empty worksheet for the checks and delete it afterwards.

## Step 2. Two new parameters

`Choose borough` already exists. Create two more, both **String** and **List**.

| Name | Values | Current value |
|---|---|---|
| `Choose one type` | Local, Limited, SBS, Express | Local |
| `Choose list` | Fullest, Emptiest | Fullest |

`Choose one type` has no "All", because the types must not be mixed. Do not use `Choose route type` from dashboard 1 here.

## Step 3. Calculated fields

### In `Busy routes`

`Route speed`
```text
{ FIXED [Route Id] : SUM([Total Miles]) / (SUM([Total Minutes]) / 60) }
```

`Route riders`
```text
{ FIXED [Route Id] : IF SUM([Total Minutes]) > 0 THEN SUM([Riders Per Day]) END }
```

`Median speed`
```text
{ FIXED [Primary Route Type] : MEDIAN([Route speed]) }
```

`Median riders`
```text
{ FIXED [Primary Route Type] : MEDIAN([Route riders]) }
```

`Quadrant`
```text
IF [Route riders] > [Median riders] AND [Route speed] < [Median speed] THEN "Busy and slow"
ELSEIF [Route riders] > [Median riders] THEN "Busy and quick"
ELSEIF [Route speed] < [Median speed] THEN "Quiet and slow"
ELSE "Quiet and quick" END
```

`Busy and slow routes`
```text
COUNTD(IF [Quadrant] = "Busy and slow" THEN [Route Id] END)
```

`Dot label`
```text
IF [Quadrant] = "Busy and slow" THEN [Route Id] END
```

`Show row`
```text
[Primary Route Type] = [Choose one type]
AND ([Choose borough] = "All" OR [Borough] = [Choose borough])
AND NOT ISNULL([Route speed])
```

`FIXED` calculates one value for each route or type and ignores the normal filters. This is why the medians stay in place. **Do not add a filter to the context on this sheet**, because a context filter would change them. The last line of `Show row` leaves out `BX18`, which has no speed data.

### In `Express load`

`Home borough`
```text
IF [Borough] = "Other" THEN "Staten Island" ELSE [Borough] END
```

`Route direction`
```text
[Route Id] + " " + [Direction]
```

`Seats taken`
```text
SUM([Load Times Trips]) / SUM([Trips Measured])
```

`Seats label`
```text
100 * [Seats taken]
```

`Fullest hour`
```text
{ FIXED [Route direction] : MAX(IF [Day Type] = "Weekday" AND [Trips Measured] >= 30 THEN [Load Times Trips] / [Trips Measured] END) }
```

`Order`
```text
IF [Choose list] = "Fullest" THEN MAX([Fullest hour]) ELSE -MAX([Fullest hour]) END
```

`Show row`
```text
[Day Type] = "Weekday" AND [Trips Measured] >= 30
AND ([Choose borough] = "All" OR [Home borough] = [Choose borough])
```

Six express routes have the borough "Other" in our route table. The capacity data places them in Staten Island, and Youssef's queries do the same. The first chart keeps "Other", like query `q6_1`.

### In `Places`

`Evening share`
```text
SUM(IF [Cluster] = "Evening" THEN [Weekday Riders Per Day] END)
/ SUM(IF [Kind] = "Stations" THEN [Weekday Riders Per Day] END)
```

`Show row`
```text
[Kind] = "Stations" AND ([Choose borough] = "All" OR [Borough] = [Choose borough])
```

## Step 4. The four numbers (KPIs)

Build them like the KPI sheets of dashboard 1 (its step 5), without a Mode filter and without `Show row`. All use the colour `#257de0`.

The quick way: right-click the tab `KPI speed lost` of dashboard 2 and choose **Duplicate**. Drag the old field off **Text** and drag the new one on. Tableau then resets the text, so open **Text > ...** again: left aligned, the number bold in size 20, and the small text grey in size 9.

| Tab name | Source | Field on Text | Format | Must show | Text under it |
|---|---|---|---|---|---|
| `KPI busy slow` | Busy routes | Busy and slow routes | Number, 0 decimals | 102 | of 346 routes are busy and slow |
| `KPI fullest` | Express load | Fullest hour, as **Maximum** | Percentage, 0 decimals | 82.39%, so 82% | of seats at most (SIM8 S, 13:00) |
| `KPI average load` | Express load | Seats taken | Percentage, 0 decimals | 36.33%, so 36% | of express seats taken on average |
| `KPI evening` | Places | Evening share | Percentage, 0 decimals | 45.04%, so 45% | of station riders: Evening group |

## Step 5. Busy and slow routes (Q6, Youssef)

1. New worksheet, name `Busy and slow`, source `Busy routes`.
2. Drag **Route riders** to **Columns** and **Route speed** to **Rows**. Right-click each pill and choose **Measure > Average**.
3. Drag **Route Id** to **Detail**. Set the mark type to **Circle**.
4. Drag **Show row** to **Filters** and tick **True**. The bottom left must show **226 marks**.
5. Drag **Quadrant** to **Color**. Busy and slow `#257de0`, the other three `#cfd5dd`. If you add a white border, check on the dashboard that small dots do not disappear.
6. Drag **Median riders** and **Median speed** to **Detail**, both as **Average**.
7. Right-click the horizontal axis and choose **Add Reference Line**. **Line**, **Entire Table**, value **AVG(Median riders)**, label **None**, dotted grey line. Do the same on the vertical axis with **AVG(Median speed)**. Do not choose Tableau's own "Median", because it would move with the borough.
8. Double-click the vertical axis, untick **Include zero**, and set the title to `Bus speed (mph)`. The title of the horizontal axis is `Riders per day, Monday to Friday`.
9. Drag **Dot label** to **Label**, size 8. Tableau hides labels that overlap, so it may choose other routes than the preview.
10. Drag **Borough** and **Primary Route Type** to **Tooltip**. Set the riders to 0 decimals and the speed to 1 decimal:

    ```text
    <Route Id>, <ATTR(Primary Route Type)>, <ATTR(Borough)>: <Quadrant>
    <AVG(Route riders)> riders per day, Monday to Friday
    <AVG(Route speed)> mph on average
    ```

11. Title: `Are busy routes also slow?` Second line: `One dot is one route. Blue = more riders and slower than the median of its type (dotted lines)`. **Entire View**.
12. **Check:** in the legend, right-click **Busy and slow > Keep Only**. It must show **74 marks**. Press **Ctrl + Z**. The lines are at **3,597** riders and **7.36** mph.

## Step 6. The fullest and emptiest buses (Q7, Youssef)

1. New worksheet, name `Seats by hour`, source `Express load`.
2. Convert **Hour** to a **Dimension**, as in step 6 of dashboard 1. Drag it to **Columns**, and **Route direction** to **Rows**.
3. Drag **Show row** to **Filters**, tick **True**, and choose **Add to Context**. On this sheet the context is needed, so that the top 15 is chosen after the filters.
4. Drag **Route direction** to **Filters**, tab **Top**, **By field**: Top **15** by **Order**. If the list does not offer this field, choose **By formula** and type `[Order]`.
5. Sort **Route direction** by **Field**, **Descending**, field **Order**.
6. Mark type **Square**. Drag **Seats taken** to **Color** and **Seats label** to **Label**.
7. **Color > Edit Colors**: **Custom Sequential**, `#257de0`. Click **Advanced**, tick **Start** and type `0`, tick **End** and type `1`.
8. Format the label as **Number (Custom)** with 0 decimals, size 7, colour `#1f2933`. The squares are too narrow for a `%` sign, so the second line of the title says percent. If the dashboard shows `##`, remove the label and keep the colour legend, as on the heatmaps of dashboard 1. Format **Seats taken** as **Percentage** with 0 decimals for the tooltip.
9. **Entire View**. Hide both field labels, and set the font of the names to 8.
10. Drag **Home borough** and **Trips Measured** to **Tooltip**:

    ```text
    <Route direction>, <ATTR(Home borough)>, <Hour>:00
    <AGG(Seats taken)> of seats taken, at the fullest point of the route
    <SUM(Trips Measured)> measured trips
    ```

11. Title: `When are express buses fullest or emptiest?` Second line: `Percent of seats taken, weekdays, April to September. Ranked by the fullest hour. Blank = under 30 trips`.
12. **Check:** the first row is `SIM8 S` with **82** at 13:00, and the second is `BXM7 S` with **78** at 4:00. With **Emptiest**, the first row is `QM12 E`, and its highest value is **17** at 17:00.

## Step 7. The daily patterns (Q8, Vincent)

1. New worksheet, name `Daily patterns`, source `Patterns`.
2. Drag **Kind** to **Columns**, then **Hour** to the right of it. Make Hour a **Dimension** and **Continuous**.
3. Drag **Share** to **Rows** and **Cluster** to **Color**. Mark type **Line**.
4. Colours, the same as in the report:

   | Group | Colour |
   |---|---|
   | Morning | `#f47230` |
   | Two-peak | `#8a8a8a` |
   | Evening | `#257de0` |
   | All-day | `#257de0` |
   | Peak-only | `#00b894` |

5. Drag **Cluster** to **Label**. Click **Label**, choose **Min/Max**, scope **Line**, field **Share**, and untick **Label minimum value**. Each line then has its name at its highest point. All-day and Evening are both blue, but they are in different panels and both have a name.
6. Format the vertical axis as **Percentage** with **1** decimal, and delete its title. The tooltip uses the same format, so with 0 decimals it would show 19% and not 19.3%. For the horizontal axis choose **Custom** with a fixed start 0 and a fixed end 23, a tick every **6** hours, the number format `0":00"`, and no title.
7. Hide the field label `Kind`. **Entire View**.
8. Drag **Places** to **Tooltip**:

    ```text
    <Cluster> (<SUM(Places)> places) at <Hour>
    <SUM(Share)> of a weekday's riders
    ```

    Do not type `:00` after the hour here, because the format of step 7.6 already adds it.

9. Title: `Which daily patterns exist?` Second line: `Share of weekday riders in each hour. Each route or station in a group counts the same`.
10. **Check** the highest point of each line: Peak-only **19.3%** at 7:00, All-day **9.6%** at 7:00, Morning **15.3%** at 7:00, Two-peak **12.0%** at 8:00, and Evening **13.1%** at 17:00.

This sheet has no `Show row`. It always shows the whole city.

## Step 8. The map of the groups (Q8, Vincent)

1. New worksheet, name `Group map`, source `Places`.
2. Build it like the station map of dashboard 1 (its step 10): **Longitude** and **Latitude** as **AVG**, mark type **Circle**, light background.
3. Drag **Show row** to **Filters** and tick **True**. Drag **Place Id** to **Detail**. You must see **426 marks**.
4. Drag **Cluster** to **Color**, with the colours from step 7, opacity 75% and no border. On dashboard 1, a white border hid the small circles. Drag **Weekday Riders Per Day** to **Size**. If it is a dimension, choose **Convert to Measure** first.
5. Drag **Name** and **Borough** to **Tooltip**:

    ```text
    <ATTR(Name)>, <ATTR(Borough)>
    Group: <Cluster>
    <SUM(Weekday Riders Per Day)> riders on a typical weekday
    ```

6. Title: `Where are the station groups?` Second line: `Orange = Morning, grey = Two-peak, blue = Evening. Larger circle = more weekday riders`. A longer line does not fit.
7. **Check** the groups: drag **Cluster** to **Filters**, tick one group and read the marks at the bottom left. It must be 187 Morning, 138 Two-peak and 101 Evening. Remove the filter again. A click on the legend only highlights the group, so the number of marks does not change.

On dashboard 1 orange means subway. Here it means the group Morning, and the second line of the title says so.

## Step 9. Put the dashboard together

1. **New Dashboard**, name `3 Demand and capacity`. **Fixed size 1200 x 900**, **Floating**, and **Range** at the end, as in dashboard 1.
2. Type these positions in the **Layout** tab, and press **Tab** after each number. The three parameters appear by themselves with the first two charts.

| Object | x | y | w | h |
|---|---|---|---|---|
| Text: title | 20 | 5 | 660 | 60 |
| Parameter: Choose borough | 690 | 5 | 150 | 55 |
| Parameter: Choose one type | 860 | 5 | 150 | 55 |
| Parameter: Choose list | 1030 | 5 | 150 | 55 |
| `KPI busy slow` | 20 | 70 | 282 | 80 |
| `KPI fullest` | 312 | 70 | 282 | 80 |
| `KPI average load` | 604 | 70 | 282 | 80 |
| `KPI evening` | 896 | 70 | 282 | 80 |
| `Busy and slow` | 20 | 160 | 570 | 325 |
| `Seats by hour` | 600 | 160 | 580 | 325 |
| `Daily patterns` | 20 | 495 | 570 | 365 |
| `Group map` | 600 | 495 | 580 | 365 |
| Text: note | 20 | 862 | 1160 | 36 |

3. **Title:** `DEMAND AND CAPACITY: which routes are busy, slow or full?` (size 13, bold, as on dashboard 1). Second line: `New York City buses and subway, 2023` (size 10, grey).
4. **Parameters:** show all three and give them the titles `Borough`, `Type (top left chart)` and `List (top right chart)`.
5. Delete the three legends: click each one in **Item hierarchy**, then the small **x** at its corner. Untick **Show title** for the four numbers.
6. **Note** (size 8, grey):

   ```text
   Bus speed is not proof of traffic. The four numbers at the top and the daily patterns do not follow the filters. 102 counts all route types, and the chart shows one type.
   Seats: 79 express routes, April to September, at the fullest point of the route. The average of 36% includes weekends. Bus riders and speeds are for Monday to Friday, including holidays.
   ```

7. **Link the two lower charts:** **Dashboard > Actions > Add Action > Highlight**. Source and target: only `Daily patterns` and `Group map`. Run on **Hover**. Selected field: **Cluster**. Point at a line to see its stations on the map, or at a station to see its line.
8. **Labels on the lines:** the chart is smaller here, so `Two-peak` and `All-day` may lie on a line. Click the highest point of the line once, move the mouse away until the tooltip is gone, and drag the name to a free place.

## Step 10. Test it

First compare with the result files, with the filters on All, Local and Fullest.

| Object | Result file | Must be |
|---|---|---|
| Busy and slow | `outputs/sql/q6_1_busy_and_slow_routes.csv` | 102 rows with this quadrant, 74 of them Local |
| Fullest hour and the list | `outputs/sql/q7_2_fullest_and_emptiest_hour.csv` | The highest values of `fullest_percent` |
| Average load | `outputs/cleaning/capacity_traffic_results.json` | 36.3% |
| Evening stations | `outputs/eda/q8_results.json` | `share_of_weekday_riders` 0.4504 |

Then test the filters. These values were calculated from the same files with Pandas, and the finished dashboard shows the same ones.

| What to look at | Bronx, Local, Fullest | Queens, Express, Emptiest | Manhattan, SBS, Fullest |
|---|---|---|---|
| The four numbers and the daily patterns | No change | No change | No change |
| Blue dots | 13 of 42 | 4 of 30 | 5 of 9 |
| Median lines, riders and mph | 3,597 and 7.36 | 595 and 13.05 | 7,829 and 8.27 |
| First row of the list | BXM7 S, 78% at most | QM12 E, 17% at most | Empty |
| Map: Morning, Two-peak, Evening | 52, 15, 1 | 53, 17, 7 | 12, 31, 80 |

**These are correct, not errors:**
- The list is empty for Manhattan, which has no express route in the data, and for Other, because those six routes are shown in Staten Island.
- The top left chart is empty for Manhattan with Express, Queens or Staten Island with SBS, and Other with Limited. There are no such routes.
- The map is empty for Other, because every station has a borough.
- Staten Island with Local has 19 dots and none is blue.
- Staten Island has only 2 stations on the map. The other 19 have no ridership data.
- The list Emptiest leaves out hours in which none of its buses has 30 measured trips.

## Step 11. Save, screenshot and push

Set the filters back to All, Local and Fullest. Use **File > Save**, save a screenshot as `tableau\dashboard3.png`, and close Tableau. Then run one after another:

```powershell
git pull
```
```powershell
git add tableau/transportation_dashboard.twbx tableau/dashboard3.png
```
```powershell
git commit -m "Build dashboard 3 for Q6, Q7 and Q8"
```
```powershell
git push
```

## If something is wrong

| You see | Probably | Do this |
|---|---|---|
| The dotted lines move with the borough | A filter is in the context, or the line uses Tableau's own median | Steps 5.4 and 5.7 |
| Riders six times too high | Route riders is added over the six time periods | Step 5.2: use Average |
| Fewer than 15 rows in Queens | The top 15 ran before the filters | Step 6.3: Add to Context |
| All seats look dark blue | The colour scale is automatic | Step 6.7: 0 to 1 |
| 739 marks on the map, or a message about unknown places | Bus routes are included, and they have no location | Step 8.3: `Show row` |
| Two peaks added together in one line | **Cluster** is not on Color | Step 7.3 |
