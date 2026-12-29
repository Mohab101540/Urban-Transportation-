# 21. Recommendations

The recommendations are for planners at the MTA and NYC DOT. Each one states the evidence and what must be checked before money is spent. None of them was tested, so we do not predict how much time or how many riders each would gain.

## 21.1 Repeat the measurements with newer data

This should come first, because the network has changed since 2023. Congestion pricing began in January 2025, and nearly all buses in Manhattan became faster in its first month, by up to 5% (Office of the New York City Comptroller, 2025). The redesigned bus network in Queens has been in full operation since September 2025 (MTA, 2025), which may have changed routes such as `Q44+` and `Q23`.

Our scripts can process another year once the dates in the download script are changed and the cleaning checks are reviewed. The results for Manhattan and Queens need this step most. If a segment below no longer loses much time, it should leave the list.

## 21.2 Study the segments that lose the most bus time

We recommend a detailed street study of the five segments at the top of the list from Q5.

| Route and direction | Segment | Speed lost at peak | Bus-hours lost in 2023 |
|---|---|---|---|
| `Q44+` southbound | Main St/39 Av to Merrick Bl/Archer Av | 32.5% | 3,994 |
| `M15+` southbound | 2 Av/E 96 St to Allen St/E Houston St | 23.6% | 3,569 |
| `BX12+` westbound | Amedola Pl/Wilkinson Av to Broadway/W 207 St | 21.3% | 3,077 |
| `M15+` northbound | 1 Av/E 14 St to 1 Av/E 97 St | 26.8% | 2,839 |
| `B35` westbound | Hegeman Av/Watkins St to Church Av/McDonald Av | 31.8% | 2,618 |

The study should first record which measures already exist on each street. The `M15` corridor, for example, already had transit signal priority by 2017. This technology changes traffic signals to help buses pass. NYC DOT reported that it reduced bus travel times by about 18% on average over five corridors, with results between 5% and 30% (NYC DOT, 2017). The two `M15+` segments still lost time in 2023, so another measure may be needed there.

These five segments are long, about 4 to 6 miles each. The study must find the exact blocks where buses wait, which our data cannot show.

## 21.3 Make sure that bus priority covers the whole afternoon

The afternoon peak is the slowest period in every borough, and 77% of the segments lose more speed then than in the morning. Local buses are slowest of all at 15:00, before the busiest hour of the afternoon. We recommend checking whether bus lanes and their enforcement are active from 14:00 to 18:59 on the slowest streets.

Current bus lane hours are not part of our data. They must be compared with our hourly speeds, street by street.

## 21.4 On busy and slow local routes, measure the time at stops

Local routes such as `B41`, `B35`, `Q23` and `M15` have many riders and a low speed. Part of their travel time is spent at stops while passengers board. Where this part is large, faster boarding would help more than a bus lane. The Comptroller reports that boarding through all doors helped to improve speeds on Select Bus Service routes by up to 19%. It adds that the MTA dropped its plan to extend this to other routes because of fare evasion (Office of the New York City Comptroller, 2025). Any new proposal would have to deal with this problem.

Our data gives one travel time for each segment and cannot separate stopping from driving. We therefore recommend measuring the time at stops on these routes first. The result decides which measure is suitable.

## 21.5 Plan express seats by direction and hour

Average load is a poor guide for express buses. We recommend reviewing capacity for each direction and hour, and watching the five route directions that reached 70% of their seats: `SIM8`, `BXM7`, `SIM1C` and `SIM4C` southbound, and `BM2` westbound. The highest two values rest on only 99 and 81 measured trips in 26 weeks, so they justify more measurement before any extra bus.

The emptiest directions should not be cut without a second look. `QM12` eastbound never passes 17% in any hour, but `QM12` westbound reaches 48% at 07:00. Removing the empty trip could also remove the bus that makes the useful one.

## 21.6 Test midday service before judging the demand

The 57 Peak-only routes rarely run at midday, and 30 of them are in Staten Island. The data cannot say whether people there would use a midday bus. A trial on one or two of these routes, for a fixed period and with a target agreed in advance, would answer the question better than further analysis of the present data.

## 21.7 Match station staff to the type of station

Morning stations have about half of their weekday riders between 05:00 and 09:59, and Evening stations about half between 15:00 and 19:59. Staff at entrances and the timing of repair work could follow these groups and use fewer citywide hours. Before that, the number of people who leave each station should be added, because our data records only entries.

## Sources cited in this section

- Metropolitan Transportation Authority. (2025, September 3). *MTA fully implements Queens bus network redesign* [Press release]. Mass Transit. https://www.masstransitmag.com/bus/press-release/55313893/metropolitan-transportation-authority-ny-mta-mta-fully-implements-queens-bus-network-redesign
- New York City Department of Transportation. (2017, July 24). *DOT releases status report on "Transit Signal Priority" technology used to speed MTA buses* [Press release]. https://www.nyc.gov/html/dot/html/pr2017/pr17-055.shtml
