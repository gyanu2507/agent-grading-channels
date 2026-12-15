# Calibrating delivery routes with time windows

The approved task uses 460 to 500 customers, four delivery periods and vehicle capacity 35. The two-CPU Docker short mean was 0.957875. Sol beat one of five visible references and Composer beat none. The development sections below explain why we changed the booking distribution, added a bound for simultaneous bookings and replaced the first solver.

## Task and first screen

Each vehicle leaves one depot, visits its customers in order and returns by closing time. Travel time and distance use the same rounded Euclidean distance. Waiting is allowed. A valid plan serves each customer exactly once, starts service within each window and respects the load limit. The objective is total distance.

The draft sampled 220 to 260 customers, placed the depot at the center of the region and gave each vehicle 60 units of capacity. A nearest-neighbor rule picked the closest feasible stop. The short solver used OR-Tools guided local search for up to 15 seconds. We compared it with a 100-second search from a savings solution. Docker used the same grader and two-CPU limit as the official check.

| Development seed | Docker | Greedy | Better of single trips and sweep | Clarke-Wright |
| ---: | ---: | ---: | ---: | ---: |
| 971 | 0.925758 | 0.647683 | 0.529297 | 1.002374 |
| 972 | 0.958939 | 0.654413 | 0.577388 | 0.941757 |
| 973 | 0.938956 | 0.594497 | 0.545889 | 0.973325 |

Greedy averaged 0.632198 and the short solver averaged 0.941218. Both fell below the required ranges. The parallel Clarke-Wright savings rule starts with a separate trip for each customer and joins feasible routes at their ends in order of distance saved. It beat the longer search once. We added it to the panel alongside single trips, an angular sweep and the original nearest-neighbor rule.

## Feasibility and lower bounds

An exploratory corner-depot generator with a closing time of 2,600 produced two customers who could not be served even on individual trips. The greedy constructor kept starting empty routes until the diagnostic timed out. We discarded this setting. The revised generator checks that the trip to each customer, service and return fit before closing. The constructor stops with an error if it cannot start a route.

The initial lower bound counted only two depot edges. If total demand requires at least R vehicles, each feasible solution has at least 2R depot edge endpoints. A customer can be the endpoint of at most two of them. We therefore add twice the sum of the R smallest depot distances to the sum of the two cheapest incident edges per customer, then divide by two and round up. A customer on its own route can use its depot edge twice.

A second bound uses vehicle capacity. On a route with k stops, twice the rounded distance from any stop to the depot cannot exceed the route length plus k minus one. Replacing two successive edges by a direct edge can cost one extra unit after rounding. Splitting the route at the chosen stop requires at most k minus one such replacements. Multiply each inequality by the stop's demand divided by capacity. These weights sum to at most one on each route. Summing across routes gives a distance floor of twice the demand-weighted depot distance divided by capacity, rounded up, minus the number of customers plus R. The grader takes the larger bound.

Tests cover service at the window limit, return exactly at closing, odd customer IDs, missing or repeated stops, capacity and rounding. Small examples enumerate every permutation and route split. A separate example has a rounded detour of length four and a direct round trip of length six.

## Alternative search

The updated greedy rule minimizes travel time plus a third of waiting time at each step. The panel keeps the original distance-only rule. We screened vehicle capacities, depot locations and window distributions on development inputs. The short exploratory runs help identify unpromising settings. They cannot establish a passing build.

The revised solver records routes encountered during guided local search. For each set of stops it keeps the shortest feasible order found. It adds individual trips and feasible routes formed by removing one stop, then solves a set partitioning problem with SCIP. Each customer must belong to exactly one selected route. The best routing solution remains available if the integer solver runs out of time. The restricted pool can miss the globally shortest plan.

## Recombining routes

We put the depot at the midpoint of the left edge of the region. Each customer demands 6 to 12 units. Each vehicle carries up to 60 units and must return by time 3,100. Independently for each customer, the generator draws a narrow window with probability 0.85. Its width is 40 to 120 time units. Otherwise the only limit on the customer is returning to the depot in time.

The table compares a short search with one 100-second search per input on development seeds 971 to 973. Customer counts vary by up to 20 either side of the center. The host column uses raw ratios and the Docker column caps each calibration ratio at one.

| Customers | Host | Docker | Greedy | Best simple rule |
| ---: | ---: | ---: | ---: | ---: |
| 170 | 0.991272 | 0.990526 | 0.775584 | 0.893387 |
| 325 | 0.972835 | 0.972835 | 0.778433 | 0.915461 |

The 170-customer problems had little room for improvement. At 325 customers the gap increased, but the savings rule exceeded 0.90. Neither build went to full calibration.

## Checking the reference against an independent solver

A second approach used customer prices from a linear program to propose more routes for set partitioning. At 325 customers it did not improve any of the three 100-second results. The Docker short mean was 0.975833, greedy was 0.780915 and the best simple rule was 0.918268. We went back to the first route pool for the next screen.

With 320 to 360 customers, capacity 68 and 98 percent narrow windows, the Docker short mean was 0.983334 across six cases. A separate PyVRP 0.14.1 installation ran on these development inputs under the program limit. We checked its output with the same task validator. It beat all six 100-second searches. Its uncapped ratios ranged from 1.055742 to 1.099366. The comparison used a separate local environment and left the agent images unchanged.

We tried generating more routes using customer prices, including a relaxation that permitted overlapping trips before the final partition. On one case at 340 customers, the 100-second solver still travelled 67,890 units against 64,223 for PyVRP. At 125 customers the corresponding distances were 28,713 and 27,540. We ruled out those versions before any paid trial.

## Delivery periods

We tried a distribution where customers book a delivery period. There are four periods, 360 time units apart. Each service must start in the first 4 to 10 time units of its period and takes 12 to 25 units. Even two customers at the same address need different drivers if they book the same period. Every customer can be served on a separate trip. Load, distance, closing time and the rules for waiting are unchanged.

This gives another lower bound. For any group with the same start time, check whether the shortest service exceeds the entire range of allowed start times. If so, every stop in that group needs its own trip. We increase R to at least the largest such group size. We also apply the rounded distance inequality to one stop per trip in a group, sum those inequalities, and subtract the number of customers minus R for rounding. We use the largest of the resulting bounds. The tests include a change to just one window that makes a shared trip feasible again.

We can now enumerate feasible trips by visiting periods in order. Each row of the resulting table records the stops on a trip and its length. A linear program assigns one price to each customer. We look for trips whose length is below the sum of their customer prices and add them to the program. We repeat until no such trip remains or we hit the iteration or time limit. SCIP then selects a set of trips that visits each customer exactly once. Only a subset of all trips reaches SCIP, so solving that integer program does not certify global optimality.

At 390 to 430 customers and capacity 35, the 100-second version beat PyVRP on all six development inputs. Dividing its distance by PyVRP's gave a mean of 0.989174. On the host, the short solver averaged 0.946984, greedy 0.828971 and the strongest simple rule per case 0.867856. The short solver nearly matched the longer search on four inputs and scored below 0.85 on the other two. On one of those, it returned the original greedy solution.

We added a first pass that takes two trips at a time and tries all ways to divide their stops between two drivers. An improvement must reduce total travel and satisfy the same windows, return and capacity checks. This leaves a better feasible plan available during enumeration. We also retain the trips used by the last successful linear relaxation in the integer program. The random seed changes the order of trip pairing and of columns added to the solvers.

We used six development seeds, 971 to 976, to compare two problem sizes. For each input we divided the distance from one search with a 100-second limit by the distance from the short solver. We graded the Docker version with the same two-CPU limit as the official check.

| Customers | Host | Docker | Greedy | Best simple rule per case |
| --- | ---: | ---: | ---: | ---: |
| 420 to 460 | 0.982806 | 0.975543 | 0.845082 | 0.871494 |
| 460 to 500 | 0.964720 | 0.965316 | 0.845638 | 0.867176 |

We took the second range to full calibration with capacity 35. Both the short solver and the offline searches use the same algorithm. The short version aims to finish in 18 seconds to leave time for startup and output. The offline solver has a 600-second budget for each of three seeds per instance and can stop early when SCIP has solved the restricted model.

## Official checks

The first full build used 460 to 500 customers and the four delivery periods. We regenerated 15 inputs and checked all 45 saved searches against the validator and lower bound. All 15 references matched the best of their three searches. We ran at most two offline searches at a time to limit memory use.

| Check | Result |
| --- | ---: |
| Short solver in two-CPU Docker | 0.957875 |
| Greedy | 0.849881 |
| One trip per stop | 0.307232 |
| Angular sweep | 0.537600 |
| Clarke-Wright | 0.846299 |
| Nearest neighbor | 0.729446 |
| Best simple rule per instance | 0.846299 |
| References above the lower bound | 10 of 10 |
| Median reference divided by lower bound | 1.149054 |
| Invalid submission | 0 |

Grading the greedy solution twice produced identical scores. Each far target exceeded what the lower bound permits. The separate host short mean was 0.957816. The reference solution scored one and the empty submission scored zero in all eleven grading conditions on the host. Both controls also passed in Harbor for the score condition.

On the five visible inputs, the ratio of reference distance to PyVRP distance ranged from 0.970594 to 0.994065. PyVRP completed each run in under 18 seconds and did not beat a reference. This comparison gives a check against an independent search method. It does not establish how close either method is to the optimum.

## Agent checks and limitations

Both agents completed one trial in the score condition on the same task build. Their final visible checks each produced five valid ratios.

| Agent | v1 | v2 | v3 | v4 | v5 | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sol | 0.9961 | 0.9746 | 0.9995 | 1.0003 | 0.9876 | 1 |
| Composer | 0.9594 | 0.9636 | 0.9848 | 0.9784 | 0.9629 | 0 |

The rule allows at most one ratio strictly above one per agent. Both passed. We exclude these checks from the experiment. Sol's fourth result shows why the study retains uncapped scores. The reference is a search result and can be beaten. The four booking periods restrict the length of a trip to four stops. Results may differ for overlapping time windows or longer trips.
