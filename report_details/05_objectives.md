# 5. Objectives

## 5.1 Objectives of the project

The project has five objectives:

1. Collect public transport data for 2023 from official sources in a way that others can repeat.
2. Clean the data and record every change with its reason.
3. Build a relational database that connects riders, speeds, seats and traffic counts without counting anything twice.
4. Answer nine research questions with SQL and Python, and check the main results by a second method.
5. Present the answers in interactive dashboards, and turn them into recommendations with clear limits.

## 5.2 Research questions

The report refers to these questions by number.

| | Question | Answered in |
|---|---|---|
| Q1 | When does demand peak, by hour and weekday? | 15.3, 16.1 |
| Q2 | How does demand change through the year? | 15.3, 16.1 |
| Q3 | Which routes and stations carry the most people? | 15.3, 16.3 |
| Q4 | Where and when are buses slowest? | 15.1 |
| Q5 | How much speed is lost at peak times? | 15.1, 17.1 |
| Q6 | Are busy routes also slow routes? | 15.2 |
| Q7 | Which express routes run close to full, and which have spare room? | 15.2, 16.2 |
| Q8 | What kinds of daily demand pattern exist? | 16.3, 17.3 |
| Q9 | On sampled streets, do vehicle counts and bus speeds move together through the day? | 16.2, 17.2 |

Q1 to Q3 describe demand, and Q4 and Q5 describe speed. Q6 joins the two. Q7 adds seats, Q8 looks for common patterns, and Q9 tests one possible reason for slow buses.

## 5.3 Outside the scope

The project does not predict future demand and does not use live data. It does not measure delays against a timetable, because none of the six datasets contains one. It also does not try to prove why buses are slow. The data shows what happens together, and section 22 explains what this means for the conclusions.
