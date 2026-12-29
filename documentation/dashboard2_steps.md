# Dashboard 2: congestion, step by step

Owner: Vincent. It answers Q4 and Q5, and shows Youssef's result for Q9. Written for **Tableau Public 2026.3**.

**The message:** buses are slowest in the afternoon peak in every borough, and at peak times they are about a quarter slower than in the late evening.

![The finished dashboard](../tableau/dashboard2.png)

This is a picture of the real dashboard, built with these steps in Tableau Public 2026.3 on 28 and 29 December 2026. The steps were corrected while building. The file is `tableau/transportation_dashboard.twbx`. The first plan, drawn with Python, is [here](dashboard2_preview.png).

**Build dashboard 1 first.** Its [guide](dashboard1_steps.md) explains the basic clicks once, such as Duplicate, Entire View and Hide Title. Here we only name them.

**Never press Ctrl + S.** In Tableau Public it publishes the workbook on the internet. Use **File > Save**.

## Why it is built this way

| Decision | Reason |
|---|---|
| "All" in the speed table leaves out express buses | They use highways and run mostly at peak times, so they would make peak hours look faster. Query `q4_1` has the same rule |
| "All" in the other charts includes express buses | Each segment is compared only with itself, so highways do not distort the result. The Q5 queries have the same rule |
| Loss is compared with 21:00 to 23:59 | Service still runs then, but demand is much lower. It is not free-flowing traffic, so the real loss is probably higher |
| Ranked by hours lost, and not by percent | Percent would put quiet streets first. Hours show where the most bus time is lost |
| The map has only two groups | With many shades, 2,991 lines become one dark area |
| We say "bus speed" and never "traffic" | Passengers at stops also slow buses. Only the Q9 chart contains vehicle counts |
| The Q9 chart does not follow the filters | It has 14 counting sites, and none in Queens or Staten Island. For Manhattan, only two sites on one avenue would remain |
| Vehicles are grey and not orange | Orange means subway on dashboard 1 |

**A good question to expect:** Manhattan has the largest share of blue segments (166 of 443), so why does the list start with `Q44+`? The list measures total hours, so it favours long segments with many buses. The map measures percent, which does not depend on length.

## Step 1. Connect three more files

1. Open `tableau\transportation_dashboard.twbx`. Pull first, and tell the group that you are editing it.
2. Menu **Data > New Data Source > Text file**. Choose `v_d2_speed.csv` from `data\processed\tableau\` and name it `Speed`.
3. Do the same with `v_d2_segments.csv` and name it `Segments`. Do not join the files.
4. Connect `q9_hours.csv` from `outputs\eda\` and name it `Sites`. This is Youssef's result file. It is in the repository, so do not copy it.
5. In a new worksheet, right-click **Segment Id** in `Segments` and choose **Convert to Dimension**. It is a code, not a number.

**Check:** drag **Segment Trips** from `Speed` to **Text**. You must see **65,915,813**. In another empty worksheet, **Trips** from `Sites` must give **83,734**. Then remove both.

When you paste a formula in the next steps, first check that the formula window is open. Otherwise Tableau creates a new data source called **Clipboard**. If that happens, press **Ctrl + Z**.

## Step 2. One new parameter

`Choose borough` and `Choose route type` already exist from dashboard 1. Create one more: **String**, **List**.

| Name | Values | Current value |
|---|---|---|
| `Choose peak` | Both, Morning, Afternoon | Both |

The two old parameters are shared by the whole workbook. If you choose Brooklyn here, dashboard 1 also changes to Brooklyn.

## Step 3. Calculated fields

### In `Speed`

`Show row`
```text
([Choose borough] = "All" OR [Borough] = [Choose borough])
AND ([Route Type] = [Choose route type]
     OR ([Choose route type] = "All" AND [Route Type] <> "Express"))
```

`Bus speed (mph)`
```text
SUM([Total Miles]) / (SUM([Total Minutes]) / 60)
```

`Period`
```text
MID([Time Period], 3)
```

`Manhattan afternoon speed`
```text
SUM(IF [Borough] = "Manhattan" AND [Time Period] = "5 PM peak" AND [Route Type] <> "Express" THEN [Total Miles] END)
/ (SUM(IF [Borough] = "Manhattan" AND [Time Period] = "5 PM peak" AND [Route Type] <> "Express" THEN [Total Minutes] END) / 60)
```

### In `Segments`

`Show row`
```text
([Choose borough] = "All" OR [Borough] = [Choose borough])
AND ([Choose route type] = "All" OR [Route Type] = [Choose route type])
```

`Percent of speed lost`
```text
1 - SUM([Baseline Minutes]) / SUM([Peak Minutes])
```

`Bus-hours lost`
```text
(SUM([Peak Minutes]) - SUM([Baseline Minutes])) / 60
```

`Segments losing 20%`
```text
COUNTD(IF 1 - [Baseline Minutes] / [Peak Minutes] >= 0.2 THEN [Segment Id] END)
/ COUNTD([Segment Id])
```

`Morning`
```text
1 - SUM([Am Baseline Minutes]) / SUM([Am Minutes])
```

`Afternoon`
```text
1 - SUM([Pm Baseline Minutes]) / SUM([Pm Minutes])
```

`Chosen minutes`
```text
CASE [Choose peak]
WHEN "Morning" THEN [Am Minutes]
WHEN "Afternoon" THEN [Pm Minutes]
ELSE [Peak Minutes] END
```

`Chosen baseline`
```text
CASE [Choose peak]
WHEN "Morning" THEN [Am Baseline Minutes]
WHEN "Afternoon" THEN [Pm Baseline Minutes]
ELSE [Baseline Minutes] END
```

`Has chosen peak`
```text
NOT ISNULL([Chosen minutes])
```

`Chosen hours lost`
```text
(SUM([Chosen minutes]) - SUM([Chosen baseline])) / 60
```

`Chosen percent lost`
```text
1 - SUM([Chosen baseline]) / SUM([Chosen minutes])
```

`Loss group`
```text
IF 1 - [Chosen baseline] / [Chosen minutes] >= 0.3 THEN "30% or more" ELSE "Less than 30%" END
```

`Segment label`
```text
[Route Id] + "  " + PROPER([From Stop]) + " to " + PROPER([To Stop])
```

`Segment line`
```text
MAKELINE(MAKEPOINT([From Latitude], [From Longitude]), MAKEPOINT([To Latitude], [To Longitude]))
```

If `PROPER` gives an error, leave it out. The stop names are then in capitals.

### In `Sites`

`Complete site`
```text
{ FIXED [Site Id] : COUNT([Hour]) } = 24
```

`Vehicles index`
```text
100 * [Vehicles] / { FIXED [Site Id] : AVG(IF [Hour] >= 7 AND [Hour] <= 19 THEN [Vehicles] END) }
```

`Speed index`
```text
100 * [Mph] / { FIXED [Site Id] : AVG(IF [Hour] >= 7 AND [Hour] <= 19 THEN [Mph] END) }
```

`FIXED` calculates one value for each site, such as its average number of vehicles in daytime.

In `Speed` and `Segments`, speeds and percentages are never averaged. Each formula adds distance and time first, and divides last. Step 9 explains the one exception in `Sites`.

## Step 4. The four numbers (KPIs)

Build them like the KPI sheets of dashboard 1 (its step 5), but skip the **Mode** filter, because these files hold only buses. Do not add `Show row`. All use the colour `#257de0`. Build the first one, then use **Duplicate** for the others, replace the field on **Text**, and write the new text. Set the grey colour of the small text again after that, and keep this text under about 35 characters.

| Tab name | Source | Field on Text | Format | Must show | Text under it |
|---|---|---|---|---|---|
| `KPI speed lost` | Segments | Percent of speed lost | Percentage, 0 decimals | 25.24%, so 25% | slower at peak than late evening |
| `KPI hours lost` | Segments | Bus-hours lost | Millions (M), 2 decimals | 1,086,795, so 1.09M | bus-hours lost at peak in 2023 |
| `KPI segments` | Segments | Segments losing 20% | Percentage, 0 decimals | 68.54%, so 69% | of segments lose 20% speed or more |
| `KPI slowest` | Speed | Manhattan afternoon speed | Number (Custom), 1 decimal, suffix ` mph` | 5.33, so 5.3 mph | Manhattan, PM peak: the slowest |

## Step 5. The speed table (Q4)

1. New worksheet, name `Speed table`, source `Speed`.
2. Drag **Period** to **Columns** and **Borough** to **Rows**. Drag **Show row** to **Filters** and tick **True**.
3. Set the mark type to **Square**. Drag **Bus speed (mph)** to **Color**, and again to **Label**.
4. Sort **Period**: right-click the pill, **Sort**, by **Field**, **Ascending**, field **Hour**, aggregation **Minimum**. The order must be Night, Early, AM peak, Midday, PM peak, Evening.
5. Sort **Borough**: by **Field**, **Ascending**, field **Bus speed (mph)**. Manhattan is first.
6. **Color > Edit Colors**: **Custom Sequential**, `#257de0`, and tick **Reverse**. The slowest squares must be the darkest.
7. Right-click **Bus speed (mph)** in the Data pane and set the default number format to 1 decimal.
8. Click **Label** and set the size to 10, the colour to `#1f2933` and the alignment to centre. **Entire View**.
9. Hide both field labels (`Period` and `Borough`).
10. Tooltip, after dragging **Segment Trips** to **Tooltip**:

    ```text
    <Borough>, <Period>
    <AGG(Bus speed (mph))> mph on average
    <SUM(Segment Trips)> trips over a segment
    ```

11. Title: `When and where are buses slowest?` Second line: `Average speed in mph, darker is slower. "All" leaves out express buses, which use highways`.
12. **Check:** Manhattan in the PM peak must be **5.3**, and Staten Island at night **16.4**.

## Step 6. Speed lost at each peak (Q5)

1. New worksheet, name `Loss by borough`, source `Segments`.
2. Drag **Borough** to **Rows** and **Morning** to **Columns**.
3. Drag **Afternoon** onto the horizontal axis at the bottom, until you see **two green bars**, and drop it. Tableau now shows **Measure Values** on Columns.
4. Tableau puts **Measure Names** on **Rows** itself, to the right of Borough. Drag **Measure Names** from the Data pane to **Color** too.
5. If Afternoon is above Morning: right-click the **Measure Names** pill on Rows, **Sort**, **Alphabetic**, **Descending**.
6. Colours: Morning `#9cc3f5`, Afternoon `#257de0`.
7. Drag **Show row** to **Filters** and tick **True**.
8. Sort **Borough** by **Field**, **Descending**, field **Afternoon**.
9. Drag **Measure Values** from the **Data pane** to **Label**. Do not drag the pill from Columns, because that moves it and the bars disappear. Set the default number format of **Morning** and **Afternoon** to **Percentage**, 0 decimals.
10. Right-click the axis and untick **Show Header**. Right-click the **Measure Names** pill on Rows and untick **Show Header**. Hide the field label. **Entire View**.
11. Tooltip:

    ```text
    <Borough>, <Measure Names>
    <Measure Values> of speed lost, compared with 21:00 to 23:59
    ```

12. Title: `How much speed is lost at each peak?` Second line: `Compared with the same segments from 21:00 to 23:59. Light = morning (7-8), dark = afternoon (14-18)`.
13. **Check:** Manhattan must show **21%** and **30%**, and it is first.

This chart always shows both peaks, so `Choose peak` does not change it.

## Step 7. The segments that lose the most time (Q5)

1. New worksheet, name `Top segments`, source `Segments`.
2. Drag **Segment Id** to **Rows**, then **Segment label** to the right of it. Drag **Chosen hours lost** to **Columns**.
3. Right-click the **Segment Id** pill and untick **Show Header**. It stays in the chart, because some segments share the same label. Without the ID, Tableau would add them together.
4. Drag **Show row** to **Filters**, tick **True**, and choose **Add to Context**. Do the same with **Has chosen peak**.
5. Only after step 4, drag **Segment Id** to **Filters**, tab **Top**, **By field**: Top **10** by **Chosen hours lost**. If the list does not offer this field, choose **By formula** and type `[Chosen hours lost]`.
6. Sort **Segment Id** by **Field**, **Descending**, field **Chosen hours lost**.
7. Colour `#257de0`. Drag **Chosen hours lost** to **Label**, with 0 decimals. Hide the axis and the field labels. Set the names to size 8 (right-click a name, **Format**, **Font**). **Entire View**. Change the width of the names here on the sheet, by dragging the line between the names and the bars. On the dashboard, the same drag can change the size of the whole chart.
8. Tooltip, after dragging **Borough**, **Route Type**, **Direction** and **Chosen percent lost** to **Tooltip**:

    ```text
    <Segment label>
    <ATTR(Route Type)>, <ATTR(Borough)>, direction <ATTR(Direction)>
    <AGG(Chosen hours lost)> bus-hours lost in 2023
    <AGG(Chosen percent lost)> of speed lost
    ```

9. Title: `Which segments lose the most time?` Second line: `Bus-hours lost at peak in 2023, top 10 after the filters`.
10. **Check:** first is Q44+, Main St/39 Av to Merrick Bl/Archer Av, with **3,994**. Second is M15+ with **3,569**.

## Step 8. The map (Q5)

1. New worksheet, name `Loss map`, source `Segments`.
2. Double-click **Segment line** in the Data pane. Tableau draws a map.
3. Drag **Segment Id** to **Detail**. The bottom left of the window must show **2,991 marks**.
4. Drag **Show row** and **Has chosen peak** to **Filters** and tick **True** for both.
5. Drag **Loss group** to **Color**: "30% or more" `#257de0`, "Less than 30%" `#a3adb9`. A lighter grey is almost invisible, because the map is grey too.
6. In the colour legend, drag **30% or more** to the top, so that the blue lines are drawn over the grey ones. If grey covers blue, reverse the order.
7. Click **Size** and make the lines thin.
8. Menu **Map > Background Maps > Light**.
9. Drag **Segment label**, **Borough** and **Chosen percent lost** to **Tooltip**, and write:

    ```text
    <ATTR(Segment label)>, <ATTR(Borough)>
    <AGG(Chosen percent lost)> of speed lost
    ```

10. Title: `Where is 30% or more lost?` Second line: `Blue = 30% or more of speed lost, grey = less`.
11. **Check:** drag **Loss group** to **Filters** and tick only **30% or more**. The bottom left must show **809 marks**. Then drag **Loss group** out of **Filters**. Clicking on the legend only highlights the lines and does not count them.

## Step 9. Vehicles and bus speed (Q9)

This chart shows Youssef's result, from section 16.2.6 of the [detailed notes](../report_details/16_eda_2_load_traffic.md). For each site, the average of the hours from 07:00 to 19:59 is set to 100. A value of 150 means 50% above that average.

1. New worksheet, name `Traffic and speed`, source `Sites`.
2. Drag **Hour** to **Columns**. Right-click the pill and choose **Dimension**, then right-click it again and choose **Continuous**.
3. Drag **Complete site** to **Filters** and tick **True**.
4. Drag **Speed index** to **Rows**. Right-click the pill and choose **Measure > Median**.
5. Drag **Vehicles index** onto the vertical axis, until you see **two green bars**, and drop it. Both lines now share one axis.
6. On the **Measure Values** card, both pills must start with **MEDIAN**. If one starts with SUM, right-click it and choose **Measure > Median**.
7. Set the mark type to **Line** and check that **Measure Names** is on **Color**. Colours: Speed index `#257de0`, Vehicles index `#6b7280`.
8. Right-click **Measure Names** in the Data pane and choose **Edit Aliases**. Call them `Bus speed` and `Vehicle count`. Tableau refuses `Vehicles`, because a field already has this name.
9. Double-click the vertical axis. Keep **Include zero** and delete the axis title. Double-click the horizontal axis, choose **Custom** with a fixed start of 0 and a fixed end of 23, delete the title, and set the tick marks to every **6** hours. Then right-click the axis, choose **Format**, and enter the custom number format `0":00"`.
10. Right-click **Speed index** and **Vehicles index** in the Data pane and set the default number format to 1 decimal.
11. Tooltip:

    ```text
    <Measure Names> at <Hour>
    <Measure Values>, where 100 is the daytime average
    ```

    Do not add `:00` after the hour. The format from step 9 already adds it.

12. Title: `Are buses slower with more vehicles?` Then two lines: `Blue = speed, grey = vehicles. Daytime average = 100` and `14 counting sites on 7 streets, not the whole city`.
13. **Check:** hover over the lines and compare with `outputs/eda/q9_day_index.csv`.

| Hour | Vehicles | Bus speed |
|---|---|---|
| 2:00 | 16.3 | 170.6 |
| 8:00 | 111.1 | 109.2 |
| 16:00 | 110.5 | 89.2 |

**How to explain it:** the answer is "partly". At night few vehicles pass and buses are fast. But at 8:00 and 16:00 almost the same number of vehicles pass, and buses are clearly slower at 16:00. So the number of vehicles alone does not tell us when buses are slow. The chart shows that two things happen at the same time. It does not show that one causes the other.

**Why does this formula average the hourly speeds, when we never do that elsewhere?** The average is only the level that we call 100, and each hour counts the same, as it does for the vehicles. Dividing total distance by total time instead moves the line by at most 2.5 points and keeps its shape. We use Youssef's version, so that the dashboard and the report show the same numbers.

## Step 10. Put the dashboard together

1. **New Dashboard**, name `2 Congestion`. **Fixed size 1200 x 900**, **Floating**, and **Range** at the end, as in dashboard 1.
2. Drag the objects and type these positions in the **Layout** tab. Press **Tab** after each number, not Enter.

| Object | x | y | w | h |
|---|---|---|---|---|
| Text: title | 20 | 5 | 660 | 60 |
| Parameter: Choose borough | 690 | 5 | 150 | 55 |
| Parameter: Choose route type | 860 | 5 | 150 | 55 |
| Parameter: Choose peak | 1030 | 5 | 150 | 55 |
| `KPI speed lost` | 20 | 70 | 282 | 80 |
| `KPI hours lost` | 312 | 70 | 282 | 80 |
| `KPI segments` | 604 | 70 | 282 | 80 |
| `KPI slowest` | 896 | 70 | 282 | 80 |
| `Speed table` | 20 | 160 | 570 | 325 |
| `Loss by borough` | 600 | 160 | 580 | 325 |
| `Top segments` | 20 | 495 | 540 | 365 |
| `Loss map` | 565 | 495 | 280 | 365 |
| `Traffic and speed` | 850 | 495 | 330 | 365 |
| Text: note | 20 | 862 | 1160 | 36 |

3. **Title:** `CONGESTION: where and when do buses lose time?` (size 13, bold, as on dashboard 1). Second line: `New York City buses, Monday to Friday, 2023` (size 10, grey).
4. **Parameters:** click a chart, open its small arrow menu and choose **Parameters**. Show all three and double-click their titles to change them to `Borough`, `Bus route type` and `Peak (list and map)`.
5. Remove the legends with their small **x**. The titles explain the colours. Hide the titles of the four KPI sheets.
6. **Note** (size 8, grey):

   ```text
   Bus speed is not proof of traffic: more passengers at stops also slow buses. The four numbers at the top and the vehicles chart do not follow the filters.
   Segments need 250 trips at peak and 250 late in the evening. On the map they are straight lines between stops, not the real path.
   ```

7. **Link the list and the map:** **Dashboard > Actions > Add Action > Highlight**. Source and target: only `Top segments` and `Loss map`. Run on **Hover**. Selected field: **Segment Id**. Pointing at a bar now shows this segment on the map.

## Step 11. Test it

First compare with the results in `outputs/sql/` (for Q9, in `outputs/eda/`), with the filters on All, All and Both.

| Object | Result file | Must be |
|---|---|---|
| Percent of speed lost | `q4_q5_checks.json`, `percent_speed_lost` | 25.24 |
| Bus-hours lost | `q5_3_how_common.csv`, sum of `bus_hours_lost` | 1,086,794 (its rows are rounded) |
| Segments losing 20% | `q5_3_how_common.csv`, last two rows | 1,241 + 809 of 2,991, so 68.5% |
| Slowest borough, speed table | `q4_1_speed_by_borough_and_period.csv` | 5.33, and all 36 values |
| Loss by borough | `q5_1_loss_by_borough.csv` | The column `percent_speed_lost` |
| Top segments | `q5_2_worst_segments.csv` | The first ten rows |
| Vehicles and bus speed | `q9_day_index.csv` | The three hours in step 9 |

Then test the filters. These values were calculated from the same files with Pandas, and all of them matched in Tableau on 29 December 2026. To count the blue lines, use the temporary filter from step 8.11.

| What to look at | Brooklyn, Local, Afternoon | Bronx, Express, Both | Manhattan, All, Morning |
|---|---|---|---|
| The four numbers | No change | No change | No change |
| Speed, AM peak and PM peak | 6.4 and 5.9 | 11.3 and 10.2 | 6.1 and 5.3 |
| Speed lost, morning and afternoon | 24% and 30% | 27% and 31% | 21% and 30% |
| First segment | B46, 1,187 hours | BXM9, 1,853 hours | M15+, 1,179 hours |
| Blue lines on the map | 284 of 646 | 38 of 119 | 72 of 436 |
| Vehicles and bus speed | No change | No change | No change |

**These are correct, not errors:**
- With type All, the map has fewer lines for one peak: 2,808 for Morning and 2,966 for Afternoon. The others have too few trips in that peak.
- Some choices are empty, such as Manhattan with Express or Queens with SBS.
- Type means the type of the **segment** here. On dashboard 1 it is the main type of the **route**.

## Step 12. Save, screenshot and push

Set the filters back to All, All and Both. Use **File > Save**, save a screenshot as `tableau\dashboard2.png`, and close Tableau. Then run one after another:

```powershell
git pull
```
```powershell
git add tableau/transportation_dashboard.twbx tableau/dashboard2.png
```
```powershell
git commit -m "Build dashboard 2 for Q4, Q5 and Q9"
```
```powershell
git push
```

## If something is wrong

| You see | Probably | Do this |
|---|---|---|
| Speeds far too high in the PM peak | Express buses are included | Check `Show row` in `Speed` |
| Light squares are the slowest | The colours are not reversed | Step 5.6 |
| The map is empty or only points | Latitude and longitude are in the wrong order | `MAKEPOINT` needs latitude first |
| The map has one mark | **Segment Id** is not on Detail | Step 8.3 |
| Fewer than ten segments in a large borough | The top 10 ran before the filters | Step 7.4: Add to Context |
| `Loss by borough` changes with the peak | `Has chosen peak` is on that sheet | Remove it there |
| The Q9 lines reach values above 1,000 | Tableau adds the 14 sites together | Step 9.6: use Median |
