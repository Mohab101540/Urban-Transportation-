# Questions and answers: for all three members

Everyone should be able to answer these. Each member also has a file for their own part.

**What is the project in one sentence?**
We join public data on riders, speed and seats to find out where New York buses are busy, slow or full, and where operators could act.

**What are the main results?**
- Demand is highest at 07:00, but local buses are slowest at 15:00.
- Buses are about 25% slower at peak times than late in the evening. This adds up to 1.09 million bus-hours in 2023.
- Busy, slow and full are three different conditions. Busy local routes tend to be slower, for example, but busy express routes are not.

**What do you recommend?**
We give four steps, in this order. First, repeat the measurements with newer data, because the network has changed. Second, study the segments that lose the most bus time, on `Q44+`, `M15+`, `BX12+` and `B35`. Third, check that bus priority covers 14:00 to 18:59. Fourth, plan express seats by direction and hour.

**Did anything change after 2023?**
Yes. Congestion pricing began in January 2025, and Manhattan buses became up to 5% faster in the first month. The Queens bus network was redesigned in 2025. Our first recommendation is therefore to repeat the analysis with newer data.

**Does the M15 not have signal priority already?**
Yes, by 2017. Its segments still lost time in 2023, so we recommend a street study and do not promise what one measure would bring.

**Does the data include everyone who rides the bus?**
No. It counts riders who entered with OMNY or MetroCard. The MTA has estimated that more than 40% of bus riders do not pay. The real number is higher, and the ranking of routes could change if this share differs between routes.

**Is the data real-time?**
No. All six datasets are historical. We list this as a limitation.

**Does the project use personal data?**
No. The data has only totals for routes, stations and hours.

**Can you prove why buses are slow?**
No. We show where and when. The travel time includes stops, so traffic, passengers and signals can all play a part.

**What was the hardest part?**
The errors looked like normal data. Zeros could mean no riders or no bus, rows that looked like duplicates were parts of one hour, and a direct join would have counted riders many times.

**How can someone repeat the project?**
All scripts are in the repository. Section 25.2 of the [detailed notes](../report_details/25_appendices.md) lists the commands in order. The raw data is downloaded again, and checksums show if it has changed.

**What would you do with more time?**
Add a second year, add passenger counts at each stop, and use live vehicle positions to separate the time at stops from the time in traffic.

## Order and time

| Slides | Speaker | Time |
|---|---|---|
| 1 | Youssef | 0:35 |
| 2 to 4 | Mohab | 2:25 |
| 5 | Youssef | 1:00 |
| 6 to 8 | Mohab | 1:50 |
| 9 | Youssef | 1:15 |
| 10 to 12 | Vincent | 2:55 |
| **Total** | | **10:00** |

For the 20-minute version, use the parts of the notes marked "IF THERE IS MORE TIME", "SHOW" and "LIVE DEMO". The times are estimates for a normal speaking speed and must be tested in the rehearsal. If you run late, leave out the live demo first, and then the sentences about the query on slide 7.
