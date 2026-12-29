# Web dashboard

An interactive companion to the [Tableau workbook](../tableau/transportation_dashboard.twbx). It shows the same results in the browser, with a side menu, filters for the whole page and exports. The Tableau workbook remains the main dashboard of the project.

![Home page](home.png)

## Open it

Download the repository and double-click `web_dashboard/index.html`. It needs no installation, server or internet connection.

## Pages

| Page | Content | Questions |
|---|---|---|
| Home | Main numbers, trends, borough comparison, notable days and quick access | All |
| Demand analytics | Riders by hour, day, month, day type and borough | Q1, Q2 |
| Routes and stations | Busiest places, station map and concentration of demand | Q3 |
| Bus speed | Speed by borough and hour, speed lost at peak, segment map, vehicle counts | Q4, Q5, Q9 |
| Capacity performance | Busy and slow routes, express bus load | Q6, Q7 |
| Daily patterns | K-means groups of routes and stations | Q8 |
| Reports | The nine answers, with links to the SQL and the report | All |
| Data explorer | Search, sort and export every result table | All |
| Notifications | Unusual days, routes close to full and gaps in the data | - |
| Settings | Theme, length of the lists and side menu | - |

## Use it

- The line under each chart says which filters it follows. A filter is grey if the page does not use it.
- Click a month to see its days, a borough to filter the page, or a route, station or segment to see its details.
- Each chart can be shown as a table and saved as CSV or Excel. **Export PDF** opens the print window of the browser: choose "Save as PDF".

## How it works

`python/build_web_dashboard.py` writes `data.js` from the cleaned data with the rules of `sql/export_views.sql`. The file holds sums and the numbers to divide by, and `app.js` calculates each average again after a filter. Speed loss, clusters and vehicle counts use the whole year, because one month has too few trips or days for them.

`tests/test_web_dashboard.py` compares the data with the recorded SQL results. The charts use [Apache ECharts](https://echarts.apache.org) 5.6.0, stored in `vendor/` with its licence.

The data is historical. The page is not connected to a live source, has no accounts and sends nothing.
