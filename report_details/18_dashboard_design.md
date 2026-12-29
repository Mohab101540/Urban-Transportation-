# 18. Dashboard Design

## 18.1 Three dashboards, three messages

The dashboards are for a transport planner who has a few minutes and wants to know where to look first. Each one answers a group of our research questions and has one message.

| Dashboard | Questions | Message |
|---|---|---|
| 1. Mobility overview | Q1, Q2, Q3 | New York travels in two weekday peaks, and most of the busiest stations are in Manhattan |
| 2. Congestion | Q4, Q5, Q9 | Buses are slowest in the afternoon peak, and lose about a quarter of their late-evening speed at peak times |
| 3. Demand and capacity | Q6, Q7, Q8 | A route can be busy, slow or full, and these are three different problems |

All three are in one Tableau workbook, `tableau/transportation_dashboard.twbx`. Section 19 shows them and explains what they tell us.

## 18.2 From the database to Tableau

Tableau Public cannot connect to MySQL. The workbook therefore reads ten CSV files, one for each export view (section 15.3.5), and the result file of the Q9 script.

- **The files are not joined.** They have different levels of detail. One has a row for each route, another for each segment. Joining them would count riders more than once.
- **The files contain sums and not averages.** Tableau divides total miles by total hours after each filter. An average of the ready speeds would be wrong, because it would give a segment with ten trips the same weight as one with ten thousand.
- **The workbook contains a copy of the data.** It opens on any computer with Tableau, without the database. If the data changes, the files must be exported and connected again.

## 18.3 One layout for all three

Every dashboard has the same size, at least 1200 by 900 pixels, grows with the window, and the same order from top to bottom:

1. the question as a title, with the filters beside it;
2. four numbers that summarise the whole city;
3. two charts that answer the main question;
4. a list and a map, or two charts with more detail;
5. a note with the rules and limits a reader must know.

A reader who understands one dashboard can therefore read the others. Each chart has a question as its title, and a second line that explains the colours or the unit.

## 18.4 Why we chose each chart

| Question | Chart | Reason |
|---|---|---|
| When is demand highest? | Heatmap of weekday and hour | It shows 168 hours at once, and the peaks appear as dark blocks |
| How does demand change through the year? | Line, with the average month as 100 | The subway has almost three times the riders of the buses. The index makes the two shapes comparable |
| Which routes, stations or segments come first? | Sorted bars, top ten | Lengths are easy to compare, and the names can be read |
| Where are they? | Map | Location is part of the answer |
| Where and when are buses slowest? | Table with colours | The reader sees the pattern and can still read the exact speed |
| How much speed is lost? | Two bars for each borough | Morning and afternoon are next to each other |
| Do vehicles and speed move together? | Two lines, with the daytime average as 100 | Vehicles and miles per hour have different units |
| Are busy routes slow? | Scatter plot with two median lines | Each route is one dot, and the lines divide them into four groups |
| When are express buses full? | Grid of route and hour | A full hour can be found directly |
| Which daily patterns exist? | One line for each group | The shape of the day is the result |

The two heatmaps on dashboard 1 have separate colour scales. On one shared scale, the buses would look empty all day.

## 18.5 Colours and wording

- **Colours keep their meaning.** On dashboard 1, blue is always bus and orange is always subway. Dashboard 2 keeps blue for buses and shows other vehicles in grey. In the scatter plot of dashboard 3, blue marks the busy and slow routes and grey all others.
- **There is one exception.** In the lower half of dashboard 3, orange, grey and blue are the three groups of stations. The names are written on the lines and in the title of the map.
- **We say "bus speed" and never "traffic".** Passengers who board also slow a bus, so a low speed does not prove that there was traffic. The notes on dashboards 2 and 3 say this.
- **Missing data stays visible.** The 19 stations in Staten Island without data are small grey circles on the map of dashboard 1. On dashboard 3, hours with fewer than 30 measured trips are blank and not zero.
- **Scales do not exaggerate.** The axis of the yearly trend does not start at zero, and the chart says so. The seat colours always run from 0% to 100%, so a half-empty bus does not look full.

## 18.6 Filters and interaction

| Dashboard | Filter | What it changes |
|---|---|---|
| 1 | Borough | All charts |
| 1 | Bus route type | The bus charts only |
| 1 | Day type | The yearly trend only |
| 2 | Borough, bus route type | All charts except vehicles and speed |
| 2 | Peak | The list and the map |
| 3 | Borough | Routes, seats and the map |
| 3 | Type | The chart of busy and slow routes |
| 3 | List | Shows the fullest or the emptiest express buses |

Three decisions need an explanation.

- **The filters are parameters.** An ordinary filter works on one file, while one choice of borough must reach several. An ordinary filter for local buses would also remove every subway row.
- **The four numbers do not follow the filters.** They always describe the whole city, so each of them can be compared with its SQL result.
- **The vehicles chart does not follow them either.** It has 14 counting sites, and none of them is in Queens or Staten Island. A filter would leave too few sites for a result.

Pointing at a mark shows its name, value and unit. Some charts are also linked. Pointing at a station or segment in the lists of dashboards 1 and 2 shows it on the map. On dashboard 3, pointing at a line shows the stations of that group, and pointing at a station shows its line.

## 18.7 How we checked them

A dashboard can show a wrong number even if the data is right, for example because of a filter in the wrong place. We checked each one in three steps while building it in Tableau Public 2026.3.

1. **Totals.** After connecting a file, we compared its total or number of rows with the source.
2. **Main values.** We compared the twelve numbers at the top, the first rows of the lists and the highest or lowest values of the charts with the results of the SQL queries and Python scripts.
3. **Filters.** We calculated filtered values separately with Pandas and compared them with the dashboard. We tested two combinations on dashboard 1 and three on each of the others.

All compared values agree. We did not compare every mark or every combination of filters. The values and the steps to repeat the checks are in `documentation/dashboard1_steps.md`, `dashboard2_steps.md` and `dashboard3_steps.md`.

## 18.8 Limits of the design

- The size is meant for a computer screen. The dashboards are not designed for a phone.
- The borough is one parameter for the whole workbook. A choice on one dashboard also changes the others.
- Tableau hides labels that would overlap, so not every blue dot on dashboard 3 has a name. The name appears when the reader points at the dot.
- On the map of dashboard 2, a segment is a straight line between two stops and not the real street.
