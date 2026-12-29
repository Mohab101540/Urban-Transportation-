# Dashboard 1: mobility overview, step by step

Owner: Vincent. It answers Q1, Q2 and Q3. Written for **Tableau Public 2026.3**.

**The message:** New York travels in two weekday peaks, demand changes from month to month, and eight of the ten busiest stations are in Manhattan.

![The finished dashboard](../tableau/dashboard1.png)

This is a picture of the real dashboard, built with these steps in Tableau Public 2026.3 on 27 December 2026. The steps were corrected while building. The file is `tableau/transportation_dashboard.twbx`. The first plan, drawn with Python, is [here](dashboard1_preview.png).

**Never press Ctrl + S in Tableau Public.** It means **Save to Tableau Public**, which puts the dashboard on the internet. Always use the menu **File > Save**. Do not use the save icon in the toolbar either.

## Why it is built this way

| Decision | Reason |
|---|---|
| Buses and subway have separate heatmaps | The subway has almost three times the riders. On one colour scale, buses would look empty all day |
| The yearly trend uses an index | It compares the shape of both modes, although their size is different. 100 is the mode's average month |
| Filters are parameters | One choice must work on four files. A normal filter on "Local" would also remove every subway row |
| The four numbers at the top ignore the filters | They describe the whole city, so each one equals its SQL result |
| Blue is always bus, orange is always subway | The same colours as in our report |
| Each heatmap has a colour legend and no numbers in the squares | The squares are too narrow for a number. The legend shows the lowest and highest value, and it follows the filters |
| Stations without data have a small circle of a fixed size | With size 0 they would be invisible, and a reader would not know that data is missing |

## Step 1. Prepare the files

If you have built the [MySQL database](phase4_database.md), add `--mysql` to the command below. The files then come from MySQL. Without it they come from DuckDB, and a full comparison showed the same values, apart from rounding.

1. In PowerShell, inside the project folder, run:

   ```powershell
   .venv\Scripts\python.exe python\run_q1_q3.py
   ```

   All checks must pass. With `--mysql`, the script takes several minutes, and its last line says that the files come from MySQL.
2. The files are now in `data\processed\tableau\`.

## Step 2. Connect the four files

Do **not** drag two files into the same data source. Each file has a different level of detail, and joining them would count riders more than once.

1. Open Tableau Public. On the left, under **Connect**, click **Text file**. Choose `v_d1_daily.csv`.
2. At the top left, click the name of the data source and rename it to `Daily`.
3. Menu **Data > New Data Source > Text file**. Choose `v_d1_hourly.csv` and name it `Hourly`.
4. Repeat for `v_d1_routes.csv` (name it `Routes`) and `v_d1_stations.csv` (name it `Stations`).
5. In `Stations`, click the small type icon above **Complex Id** and choose **String**. It is a code, not a number.
6. In `Daily`, the icon above **Date** must be a calendar. If it is not, click it and choose **Date**.

Tableau normally shows `day_type` as **Day Type**, and `riders_2023` as **Riders 2023**. The formulas below use these names. If you see the names with underscores, right-click the field, choose **Rename**, and type the name used here.

Click **Sheet 1** at the bottom. In the **Data** pane on the left, you can switch between the four sources.

**Check:** drag **Riders** from `Daily` to **Text**. You must see **1,542,617,987**. Then remove it.

**Save now, before you build anything:**

1. Menu **File > Save As**.
2. Go to the project folder and make a folder named `tableau`. File name: `transportation_dashboard`. Type: **Tableau Packaged Workbook (*.twbx)**, which includes the data. Tableau suggests `.twb` first, which has no data in it.
3. After every sheet, use the menu **File > Save**. It is just above **Save to Tableau Public**, so look before you click.

If Tableau does not offer to save on your computer, stop and ask. Do **not** publish to Tableau Public as a way around it, because that puts the dashboard on the internet.

## Step 3. Create three parameters

For each one: in the Data pane, click the small arrow next to the search box and choose **Create Parameter**. Set **Data type** to **String** and **Allowable values** to **List**. Then type the values one by one, with **Enter** after each.

| Name | Values | Current value |
|---|---|---|
| `Choose borough` | All, Bronx, Brooklyn, Manhattan, Queens, Staten Island, Other | All |
| `Choose route type` | All, Local, Limited, SBS, Express | All |
| `Choose day type` | Weekday, Weekend | Weekday |

Type the values exactly like this. A parameter works for the whole workbook, so you create it only once.

## Step 4. Create the calculated fields

First click the right data source in the Data pane. Then choose **Analysis > Create Calculated Field**, type the name, paste the formula, and check that Tableau says **The calculation is valid**.

### In `Daily`

`Show row`
```text
([Choose borough] = "All" OR [Borough] = [Choose borough])
AND ([Mode] = "Subway" OR [Choose route type] = "All" OR [Route Type] = [Choose route type])
```

`Right day type`
```text
[Day Type] = [Choose day type]
```

`Weekday riders per day`
```text
SUM(IF [Day Type] = "Weekday" THEN [Riders] END)
/ COUNTD(IF [Day Type] = "Weekday" THEN [Date] END)
```

`Weekend riders per day`
```text
SUM(IF [Day Type] = "Weekend" THEN [Riders] END)
/ COUNTD(IF [Day Type] = "Weekend" THEN [Date] END)
```

`Weekend percent`
```text
[Weekend riders per day] / [Weekday riders per day]
```

`Riders per day`
```text
SUM([Riders]) / COUNTD([Date])
```

`Month index`
```text
100 * [Riders per day] / WINDOW_AVG([Riders per day])
```

### In `Hourly`

`Show row`: the same formula as in `Daily`.

`Riders per hour`
```text
SUM([Riders]) / MAX([Days])
```

Use `MAX` and not `SUM` for the days. Every borough repeats the same number of days, so `SUM` would count them many times.

### In `Routes`

`Show row`
```text
([Choose borough] = "All" OR [Borough] = [Choose borough])
AND ([Choose route type] = "All" OR [Route Type] = [Choose route type])
```

### In `Stations`

`Show row`
```text
[Choose borough] = "All" OR [Borough] = [Choose borough]
```

`Station label`
```text
REPLACE(REPLACE([Name], "/Port Authority Bus Terminal", ""), "/74 St-Broadway", "")
```

`Circle size`
```text
IFNULL([Riders 2023], 1000000)
```

The 1,000,000 is only a drawing size for the 19 stations without data. It is not a number of riders, and the tooltip never shows it.

`Data status`
```text
IF ISNULL([Riders 2023]) THEN "No data" ELSE "Has data" END
```

## Step 5. The four numbers (KPIs)

### 5.1 First number

1. Open a new worksheet and rename the tab to `KPI bus weekday`. Select the source `Daily`.
2. Drag **Mode** to **Filters**, tick **Bus**, click **OK**.
3. Drag **Weekday riders per day** to **Text** on the Marks card.
4. **Check before formatting:** it must be about **1,277,606**.
5. Right-click the pill, choose **Format**. Under **Pane > Default > Numbers**, choose **Number (Custom)**, 2 decimals, display units **Millions (M)**. It now shows 1.28M.
6. Click **Text**, then the **...** button. Keep the field, make it size 20, bold, colour `#257de0`. On a new line, type `Bus riders on an average weekday` in size 9, grey `#6b7280`. Align left.
7. Menu **Format > Shading**, and set **Worksheet** to `#f5f6f8`.
8. Right-click the title and choose **Hide Title**. In the toolbar, change **Standard** to **Entire View**.

If the text loses its grey colour after a change, set the size and colour again.

Do **not** put `Show row` on these sheets. The numbers describe the whole city.

### 5.2 The other three

Right-click the tab, choose **Duplicate**, and change what the table says. To change the field, drag the old pill off the Marks card, drop the new one on **Text**, and write the text again.

| Tab name | Mode | Field | Format | Must show | Text under it | Colour |
|---|---|---|---|---|---|---|
| `KPI subway weekday` | Subway | Weekday riders per day | Millions, 2 decimals | 3,616,778, so 3.62M | Subway riders on an average weekday | `#f47230` |
| `KPI bus weekend` | Bus | Weekend percent | Percentage, 0 decimals | 54% | Weekend bus riders, % of weekday | `#257de0` |
| `KPI subway weekend` | Subway | Weekend percent | Percentage, 0 decimals | 58% | Weekend subway riders, % of weekday | `#f47230` |

Keep the text under a number at 35 characters or fewer. A longer text does not fit on the dashboard, and Tableau then shows `####`.

## Step 6. The two heatmaps (Q1)

1. New worksheet, name `Heatmap bus`, source `Hourly`.
2. In the Data pane, right-click **Hour** and choose **Convert to Dimension**.
3. Drag **Hour** to **Columns** and **Day Of Week** to **Rows**.
4. Drag **Mode** to **Filters** and tick **Bus**. Drag **Show row** to **Filters** and tick **True**.
5. On the Marks card, change **Automatic** to **Square**. Drag **Riders per hour** to **Color**.
6. Sort the days: right-click **Day Of Week** on Rows, choose **Sort**. Sort by **Field**, order **Ascending**, field **Day Number**, aggregation **Minimum** (Tableau suggests **Count**). Before this, the week starts on Sunday.
7. Click **Color > Edit Colors**. Palette **Custom Sequential**, click the coloured square, type `#257de0`.
8. Set the toolbar to **Entire View**. The squares then touch each other.
   - Right-click the words `Hour` and `Day Of Week` beside the headers and hide these field labels.
   - Right-click an hour, choose **Format**, and set the font size to 7. For the days, use 8. Larger names may disappear on the dashboard.
   - Tableau writes the hours above the chart. That is fine.
9. In the Data pane, right-click **Riders per hour**, choose **Default Properties > Number Format > Number (Custom)** with 0 decimals.
10. Click **Tooltip** and write:

    ```text
    <Day Of Week>, <Hour>:00
    <AGG(Riders per hour)> riders in an average hour
    ```

    You can paste this text. Tableau changes the names in `< >` into fields, but only if the fields are already on the sheet. This works for every tooltip below.
11. Double-click the title: `When do buses get busy?  Darker is busier` (size 10, bold).
12. **Check:** Wednesday 7:00 must show **129,175**, the darkest square.
13. Duplicate the tab and name it `Heatmap subway`. Change the Mode filter to **Subway**, the colour to `#f47230`, and the title to `When do subway stations get busy?  Darker is busier`.
14. **Check:** Tuesday 17:00 must show **389,150**.

## Step 7. The yearly trend (Q2)

1. New worksheet, name `Trend`, source `Daily`.
2. Drag **Date** to **Columns**. Right-click the pill and choose **Month** from the **first** group (the example beside it is only a month, without a year).
3. Drag **Month index** to **Rows** and **Mode** to **Color**. Set the mark type to **Line** and the toolbar to **Entire View**.
4. Drag **Show row** to **Filters** and tick **True**. Do the same with **Right day type**.
5. Right-click the **Month index** pill, choose **Edit Table Calculation > Specific Dimensions**. Tick **only** Month of Date. The average is then taken over the 12 months of each mode.
6. Click **Color > Edit Colors**: Bus `#257de0`, Subway `#f47230`. Under **Color**, choose the line style with markers.
7. Right-click the vertical axis, choose **Edit Axis**, and untick **Include zero**. Clear the axis title.
8. Right-click the axis, choose **Add Reference Line**. Value: **Constant**, 100. Label: **None**. Choose a dashed grey line.
9. Drag **Mode** to **Label**. Click **Label**, choose **Line Ends**, and keep only **Label end of line**.
10. Right-click a month name, choose **Format**, and under **Dates** choose **Abbreviation**, with font size 8.
11. Right-click **Month index** in the Data pane and set its default number format to 1 decimal.
12. Tooltip:

    ```text
    <Mode>, <MONTH(Date)>
    Index <AGG(Month index)> (100 = average month)
    ```

    To add the real riders, first drag **Riders per day** to **Tooltip** on the Marks card. Set its default number format to 0 decimals. Then add the line `<AGG(Riders per day)> riders per day`.
13. Title: `How does demand change through the year?` (size 10, bold). Second line: `100 = the average month of each mode. The axis does not start at 0` (size 8, grey).
14. **Check:** Bus in May must be **108.6** and in December **88.2**. Subway in October must be **107.6** and in August **92.0**.

## Step 8. The busiest routes (Q3)

1. New worksheet, name `Top routes`, source `Routes`.
2. Drag **Route Id** to **Rows** and **Riders 2023** to **Columns**.
3. Drag **Show row** to **Filters** and tick **True**.
4. **Important:** right-click the **Show row** pill on Filters and choose **Add to Context**. The pill turns grey.
5. Drag **Route Id** to **Filters**. Open the tab **Top**, choose **By field**: Top **10** by **Riders 2023**, **Sum**. Click **OK**.
6. In the toolbar, click **Sort descending**.
7. Click **Color** and choose `#257de0`.
8. Drag **Riders 2023** to **Label** too. Right-click that pill, choose **Format**, and set **Number (Custom)**, 2 decimals, **Millions (M)**.
9. Right-click the horizontal axis and untick **Show Header**. Right-click the words `Route Id` above the names and choose **Hide Field Labels for Rows**.
10. In the Data pane, right-click **Weekday Riders Per Day**, choose **Convert to Measure**, and set its default number format to 0 decimals. Then drag it, **Borough** and **Route Type** to **Tooltip**, and write:

    ```text
    <Route Id>: <ATTR(Route Type)>, <ATTR(Borough)>
    <SUM(Riders 2023)> riders in 2023
    <SUM(Weekday Riders Per Day)> on an average weekday
    ```

11. Title: `Which bus routes are busiest?` Second line: `Riders in 2023, top 10 after the filters`. Set the toolbar to **Entire View**.
12. **Check:** Q58 is first with **6.64M**, then M15+ with **6.46M**.

**Why step 4 matters:** Tableau normally picks the top 10 of the whole city first, and only then keeps the chosen borough. The Bronx would show one route in place of ten. A context filter runs before the top 10.

## Step 9. The busiest stations (Q3)

1. New worksheet, name `Top stations`, source `Stations`.
2. Drag **Station label** to **Rows** and **Riders 2023** to **Columns**.
3. Drag **Show row** to **Filters**, tick **True**, and choose **Add to Context**.
4. Drag **Station label** to **Filters**, tab **Top**, **By field**: Top **10** by **Riders 2023**, **Sum**.
5. Drag **Riders 2023** to **Filters**, choose **Sum**, click **Next**, then **Special > Non-null values**. This hides Staten Island stations without data.
6. Repeat steps 6 to 9 of the routes chart, with the colour `#f47230`. Make the column of names wide enough to read them.
7. Convert **Weekday Riders Per Day** and **Weekend Riders Per Day** to measures with 0 decimals, as in step 8.10. Drag both and **Borough** to **Tooltip**, and write:

    ```text
    <Station label>, <ATTR(Borough)>
    <SUM(Riders 2023)> riders entered in 2023
    <SUM(Weekday Riders Per Day)> on a weekday, <SUM(Weekend Riders Per Day)> on a weekend day
    ```

8. Title: `Which stations are busiest?` Second line: `Riders entering in 2023, top 10 after the filters`. **Entire View**.
9. **Check:** Times Sq-42 St is first with **42.71M**. 34 St-Penn Station appears **twice**, with 16.76M and 15.05M. This is correct, because they are two stations.

## Step 10. The station map (Q3)

1. New worksheet, name `Station map`, source `Stations`.
2. Drag **Longitude** to **Columns** and **Latitude** to **Rows**. Both pills must say **AVG**. If they say SUM, right-click and choose **Measure > Average**.
3. Drag **Station label** to **Detail**. You now see 447 points.
4. Set the mark type to **Circle**. Drag **Circle size** to **Size** and **Data status** to **Color**.
5. **Color > Edit Colors**: Has data `#f47230`, No data `#9aa1ab`. Set the opacity to 60% and the border to **None**. A white border hides the small circles.
6. Click **Size** and move the slider to about a quarter from the left. The map is much smaller on the dashboard than on the sheet, so look at it again in step 11.
7. Drag **Show row** to **Filters** and tick **True**.
8. Menu **Map > Background Maps**: **Light** is already chosen. The map background needs the internet.
9. Drag **Borough** and **Riders 2023** to **Tooltip**, and write:

    ```text
    <Station label>, <ATTR(Borough)>
    Riders in 2023: <SUM(Riders 2023)> (<Data status>)
    ```

    The grey stations have no number, and `No data` explains why.

10. Title: `Where are the busy stations?` Second line: `Circle size = riders in 2023. Grey = no data`.
11. **Check:** the largest circles are in the middle of Manhattan, and 19 small grey points are on Staten Island.

## Step 11. Put the dashboard together

1. Click **New Dashboard** and name it `1 Mobility overview`.
2. On the left, under **Size**, change **Range** to **Fixed size**, choose **Custom**, and type **1200 x 900**. After the last object is in place, change it back to **Range**, with a minimum of 1200 x 900 and a maximum of 2400 x 1500. The dashboard then grows with the window, and numbers still fit on a screen with enlarged text.
3. Lower on the left, click **Floating**. Every object then stays exactly where you put it.
4. Drag each sheet onto the dashboard. Click it, open the **Layout** tab on the left, and type its position. Press **Tab** after each number. On the four KPI sheets, also untick **Show title**.

| Object | x | y | w | h |
|---|---|---|---|---|
| Text: title | 20 | 5 | 660 | 60 |
| Parameter: Choose borough | 690 | 5 | 150 | 55 |
| Parameter: Choose route type | 860 | 5 | 150 | 55 |
| Parameter: Choose day type | 1030 | 5 | 150 | 55 |
| `KPI bus weekday` | 20 | 70 | 282 | 80 |
| `KPI subway weekday` | 312 | 70 | 282 | 80 |
| `KPI bus weekend` | 604 | 70 | 282 | 80 |
| `KPI subway weekend` | 896 | 70 | 282 | 80 |
| `Heatmap bus` | 20 | 160 | 525 | 160 |
| Colour legend of `Heatmap bus` | 547 | 210 | 122 | 60 |
| `Heatmap subway` | 20 | 325 | 525 | 160 |
| Colour legend of `Heatmap subway` | 547 | 375 | 122 | 60 |
| `Trend` | 670 | 160 | 510 | 325 |
| `Top routes` | 20 | 495 | 330 | 365 |
| `Top stations` | 360 | 495 | 430 | 365 |
| `Station map` | 800 | 495 | 380 | 365 |
| Text: note | 20 | 862 | 1160 | 34 |

5. **Title:** drag a **Text** object and type `MOBILITY OVERVIEW: when and where does New York travel?` (size 13, bold). Second line: `New York City buses and subway, 2023` (size 10, grey).
6. **Parameters:** click the `Trend` sheet, open the small arrow at its corner, and choose **Parameters > Choose borough**. Repeat for the other two. They are already drop-down lists. Double-click each name and write `Borough`, `Bus route type` and `Day type (trend only)`.
7. **Legends:** keep only the two colour legends of the heatmaps, and place them as in the table. Remove the legends for the mode, the data status and the circle size with their small **x**. The titles and labels already explain those.

   **Names:** if the months stand upright, right-click one and choose **Rotate Label**. If station names are cut, drag the border between the names and the bars to the right. Times Sq has a very long name and still ends with dots. The tooltip shows it in full.
8. **Note:** drag a **Text** object and type (size 8, grey):

   ```text
   Federal holidays are not weekdays. The four numbers at the top always show the whole city. "Other" = 22 bus routes without one borough. The station charts include two tram stations.
   ```

9. **Link the station charts:** menu **Dashboard > Actions > Add Action > Highlight**. Source sheets and target sheets: only `Top stations` and `Station map`. Run on: **Hover**. Under **Selected Fields**, tick **Station label**. Pointing at a bar now shows the station on the map. To see it as a reader would, click the **Presentation Mode** icon (a screen) in the toolbar, and press **Esc** to go back.

## Step 12. Test it

First compare with the SQL results in `outputs/sql/`. Set all filters to All and Weekday.

| Object | SQL result | Must be |
|---|---|---|
| The four numbers | `q1_3_riders_by_day_type.csv` | 1,277,606 and 3,616,778 riders, 53.7% and 57.9% |
| Heatmaps | `q1_1_riders_by_hour_and_day.csv` | Wednesday 7:00, 129,175.2. Tuesday 17:00, 389,150.3 |
| Trend | `q2_1_riders_by_month.csv` | The column `weekday_index` |
| Routes | `q3_1_busiest_routes.csv` | The first ten rows |
| Stations | `q3_2_busiest_stations.csv` | The first ten rows |

To read an exact value, point at the mark and wait for the tooltip. If you click a mark, do not click **Exclude** in the small window beside it, because that removes the point. **Ctrl + Z** brings it back.

Then test the filters. The filtered values were calculated from the same files with Pandas.

| What to look at | Borough All, type All | Borough Brooklyn, type Local |
|---|---|---|
| The four numbers | 1.28M, 3.62M, 54%, 58% | **The same.** They ignore the filters |
| Bus heatmap, Wednesday 7:00 | 129,175 | 27,089 |
| Subway heatmap | Tuesday 17:00: 389,150 | Tuesday **8:00**: 111,000 is now the busiest |
| Trend, weekday, Bus in May | 108.6 | 108.2 |
| Trend, weekday, Subway in October | 107.6 | 108.1 |
| First three routes | Q58, M15+, B6 | B6, B41, B35 |
| First three stations | Times Sq, Grand Central, 34 St-Herald Sq | Atlantic Av-Barclays Ctr, Bedford Av, Jay St-MetroTech |

Then set the day type to **Weekend**, with the other two on All. In the trend, Bus in June must be 107.2 and Subway in June 107.8. No other chart may change.

**Result on 27 December 2026:** the four numbers, the first ten routes and stations, the highest value of both heatmaps, four points of the trend and every value in the filter table above were compared, and all agree.

**These are correct, not errors:**
- With borough **Other**, the subway heatmap, the stations and the map are empty. "Other" exists only for buses.
- With **Staten Island**, only two stations have bars. The other 19 have no data.
- Some choices have no routes, such as Manhattan with Express.

## Step 13. Take a screenshot and push

1. Set all filters back to All and Weekday, and use **File > Save**.
2. Click the **Presentation Mode** icon in the toolbar. Then press **Windows + Shift + S** and save the picture as `tableau\dashboard1.png`.
3. Close Tableau. Then run these commands one after another:

   ```powershell
   git pull
   ```
   ```powershell
   git add tableau/transportation_dashboard.twbx tableau/dashboard1.png
   ```
   ```powershell
   git commit -m "Build dashboard 1"
   ```
   ```powershell
   git push
   ```

Do **not** publish to Tableau Public yet. Decide that together.

The file cannot be merged by Git, so only one of us edits it at a time. Tableau does not open a workbook in an older version, so Youssef also needs 2026.3 or newer.

## If the data changes later

The `.twbx` holds copies of the four files, so running the script again does not change the dashboard. If you create new files, open each data source, choose **Edit Connection**, and select the new file in `data\processed\tableau\`. Then repeat step 12.

## If something is wrong

| You see | Probably | Do this |
|---|---|---|
| Heatmap values far too small | `SUM([Days])` in the formula | Use `MAX([Days])` |
| Every point of the trend is 100 | The index is calculated for the wrong direction | Step 7.5: tick only Month of Date |
| Fewer than ten routes in a large borough | The top 10 ran before the filter | Step 8.4: Add to Context |
| The subway disappears with a route type | `Show row` lacks the part `[Mode] = "Subway"` | Copy the formula again |
| A formula is red | A field has another name | Compare the names with step 2 |
| Days in alphabetical order | The sort is missing | Step 6.6 |
