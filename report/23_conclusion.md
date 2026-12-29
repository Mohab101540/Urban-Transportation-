# 23. Conclusion

We asked how bus demand, speed and crowding interact in New York City, and where operators could act. The main finding is that the three do not rise and fall together. They have different peak hours, different locations and different routes, so a decision based on one of them can be wrong for the others.

Time is the clearest opportunity. Buses lose speed on weekday afternoons, on the same segments throughout the year, and a small group of segments accounts for a large share of the lost hours. This makes it possible to choose where to begin. Crowding is a smaller problem on the express routes we could measure, and it appears in certain directions and hours.

The project also shows how much depends on the preparation of the data. Four route codes had to be corrected before the bus datasets matched fully. Some speed rows had to be combined, because the source had split one hour into parts. Riders could not be joined directly to segments without counting them many times. None of these problems produced an error message, and each would have changed the results without a warning. We found them by testing what one row means before using it.

The conclusions are limited to recorded riders in one year. They show planners where to look, and they do not prove why buses are slow. The next step is to repeat the analysis with data from after the changes of 2025. The scripts, the database and the dashboards were built so that this can be done without starting again.
