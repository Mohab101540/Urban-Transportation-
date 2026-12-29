# 4. Problem Statement

A bus operator with a limited budget must choose which routes to improve, at what hours, and by which measure. A slow route may need a bus lane, while a crowded route needs more seats. These choices require information about demand, speed and crowding at the same time.

The public data does not provide it in one place. Riders are published for each route and hour, speeds for each segment, month and weekday, and seat use for each express route and week. The files use different levels of detail, and a few route codes are written differently. Someone who reads one file sees only one side of the problem.

Reading them separately can also mislead. A list of the slowest streets does not show how many buses use them. A list of the busiest routes does not show whether their buses are slow or full. A simple join of riders and speeds counts the same riders once for every segment of a route, which makes the totals wrong.

This project addresses the following problem:

> **How do bus demand, bus speed and crowding interact across New York City, and where could operators act on it?**

The answer is intended for planners at the MTA and NYC DOT. It should tell them where to look first and which measure fits the problem they find there.
