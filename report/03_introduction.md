# 3. Introduction

## 3.1 Background

More than 1.1 million New Yorkers ride the bus every day, and they have had lower incomes than subway riders and drivers for decades (Office of the New York City Comptroller, 2025). In 2024, the average bus in the city travelled at 8.17 mph (Office of the New York City Comptroller, 2025). Slow buses therefore affect many people who depend on public transport and may have few alternatives.

Two organisations share the work of improving this service. The Metropolitan Transportation Authority (MTA) runs the buses and the subway, and decides routes and timetables. The New York City Department of Transportation (NYC DOT) manages the streets, including bus lanes and traffic signals. Both publish detailed data about how the network is used.

## 3.2 What this project does

We combine six of these public datasets to study when and where people travel, how fast buses move, and how full express buses are. The study covers New York City in 2023. Buses are the main subject, because they are the only mode for which we found public data on riders, speed and seats that could be joined. Subway data adds the demand at stations, and traffic counts add the number of vehicles on a sample of streets.

The work follows the full path from raw data to a decision. We collected the data with Python, checked and cleaned it, and loaded it into a MySQL database. SQL queries and Python scripts answer nine research questions, and three Tableau dashboards present the answers. An additional web version (section 25.4) needs no special software.

## 3.3 How to read this report

Sections 4 and 5 define the problem and the research questions. Sections 6 to 12 describe the data and how we prepared it. Sections 13 to 15 cover the database and the queries, and sections 16 to 19 present the results. Sections 20 to 23 discuss what the results mean, what operators could do, and how far the conclusions can be trusted.

Four terms appear throughout the report:

| Term | Meaning in this report |
|---|---|
| Segment | The stretch of a bus route between two stops where buses are timed |
| Bus-hour | One bus in operation for one hour |
| Load | The share of a bus's 55 seats that is occupied where the bus is fullest |
| Peak | On weekdays, 07:00 to 08:59 and 14:00 to 18:59 |

## Sources cited in this section

- Office of the New York City Comptroller. (2025, April 10). *Behind schedule: How New York City's bus system slow rolls riders*. https://comptroller.nyc.gov/reports/behind-schedule-how-new-york-citys-bus-system-slow-rolls-riders
