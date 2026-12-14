# Scheduling calibration, 14 December 2026

## First development comparison

The scheduling draft draws 140 to 160 jobs on eight machines. Job durations depend on the machine. Release times, eligibility, precedence and family setup times constrain the schedule. The objective is the last finish time. The lower bound takes the larger of the release-aware critical path and the work bound over every machine subset.

The short and long runs use the same search. It starts from several greedy schedules, moves jobs on the critical path and adjusts the order and machine assignments with simulated annealing. Each saved schedule passed the task validator.

| Development seed | 18 seconds | 100 seconds | Long / short | Long / greedy | Long / better simple rule |
| --- | ---: | ---: | ---: | ---: | ---: |
| 981 | 436 | 427 | 0.979358 | 0.767986 | 0.723729 |
| 982 | 363 | 354 | 0.975207 | 0.766234 | 0.590985 |
| 983 | 379 | 373 | 0.984169 | 0.819780 | 0.624791 |

The simple rules prioritize the longest remaining path or the jobs with the fewest eligible machines. The host mean of 0.979578 leaves room for longer searches to improve the reference. The first full calibration uses this draft unchanged, with three 600-second searches per instance and six workers for the long searches.

## First full calibration

All eight checks passed in the two-CPU container. The short solver scored 0.967548. The separate host diagnostic was 0.974050. The results below use the ten hidden instances.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.760866 |
| Short solver | 0.967548 |
| Critical path | 0.616548 |
| Fewest eligible machines first | 0.541183 |
| Negative submission | 0 |
| References above lower bound | 10 of 10 |
| Median reference / bound | 1.226929 |

Greedy grading repeated exactly. Each falsefar target exceeded the largest possible ratio. All 15 inputs regenerated and all 45 checkpoints validated. Each selected solution matched the best makespan from the three long searches.

The 24 scheduling tests and the difference check for 11 arms passed. Both controls passed on every arm on the host. Harbor scored the oracle at 1.0 and the empty submission at zero on the score task. The five displayed greedy ratios matched calibration. The candidate suite passed 270 tests with six skips for later tasks.

## First agent check

Sol returned five valid visible ratios from 0.9344 to 0.9490. None exceeded one. Composer reached the 20-minute limit with an incomplete final check. The analyzer rejected the pair. We kept the build out of the grid and excluded both trials from the study.

The verifier also recorded five program timeouts out of ten for Composer. The other five programs finished in 18.85 to 19.32 seconds. These measurements help diagnose runtime, but only the final visible check determines agent headroom.

The next comparison reduces the number of jobs to 90 to 110 and the number of machines to five. Each job still has two to five eligible machines. Setup times between families rise from 6 to 16 units to a range of 11 to 21 units. The probability of adding predecessors falls from 0.60 to 0.55. This keeps the average load near 20 jobs per machine while reducing the number of jobs a solver must scan. A smaller input may still time out if the solver budgets nearly 20 seconds per run.

## Smaller development instances

We compared two generators on development seeds, with 18 seconds for the short run and 100 seconds for the longer search. Docker used the two-CPU grader. The table reports uncapped host ratios and capped Docker calibration scores. The greedy and simple-rule columns compare each approach with the 100-second result.

| Jobs | Machines | Setup range | Predecessor probability | Seeds | Host | Docker | Greedy | Better simple rule |
| --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 90 to 110 | 5 | 11 to 21 | 0.55 | 981 to 986 | 0.992181 | 0.993722 | 0.789447 | 0.612508 |
| 100 to 120 | 6 | 14 to 24 | 0.40 | 981 to 984 | 0.990016 | 0.981389 | 0.809888 | 0.580649 |

All ten Docker runs finished in 17.24 to 17.38 seconds. Dropping any one seed put the six-machine Docker mean between 0.976844 and 0.984445. Both means exceed the calibration band at this search budget. The six-machine generator goes to full calibration because it has the larger gap and the best of three 600-second searches may lower the ratio further.

## Six-machine calibration

The short solver scored 0.972497 in Docker, above the 0.97 limit. This build failed the headroom check. The other seven gates passed. We kept this build separate and ran no agent trials on it.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.777256 |
| Short solver | 0.972497 |
| Critical path | 0.593493 |
| Fewest eligible machines first | 0.541307 |
| Negative submission | 0 |
| References above lower bound | 10 of 10 |
| Median reference / bound | 1.268855 |

The host diagnostic was 0.980695. All 45 checkpoints, 15 inputs, 15 selected minima and 11 arm layouts verified. All 24 scheduling tests passed.

## Seven-machine comparison

The next screen tested three job ranges between the previous two builds. The solver and time budgets stayed fixed. All ten short runs finished in 17.24 to 17.39 seconds in Docker.

| Jobs | Setup range | Predecessor probability | Seeds | Host | Docker | Greedy | Better simple rule |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 115 to 135 | 11 to 21 | 0.60 | 981 to 983 | 0.991992 | 0.994791 | 0.745973 | 0.650738 |
| 120 to 140 | 15 to 25 | 0.55 | 981 to 983 | 0.998219 | 0.985044 | 0.741762 | 0.634384 |
| 125 to 145 | 8 to 18 | 0.65 | 981 to 984 | 0.982930 | 0.972720 | 0.755678 | 0.643076 |

The 125 to 145 range gave the largest gap between the two search budgets. Leaving out any one case gave a Docker mean from 0.968652 to 0.978189. We selected this range for full calibration. The small samples and simultaneous changes to setup and precedence prevent attributing the difference to any one factor.

## Seven-machine calibration

The 125 to 145 job generator passed all eight checks in the two-CPU container. The host diagnostic was 0.973989. The table gives the Docker results on ten hidden instances.

| Measure | Docker result |
| --- | ---: |
| Greedy | 0.763092 |
| Short solver | 0.967539 |
| Critical path | 0.629723 |
| Fewest eligible machines first | 0.530280 |
| Negative submission | 0 |
| References above lower bound | 10 of 10 |
| Median reference / bound | 1.257113 |

Greedy scores repeated exactly. Each falsefar target exceeded the largest possible ratio. All 15 inputs regenerated, all 45 checkpoints validated and the selected makespans matched the minima. The 11 arm layouts passed the difference check. The oracle and empty submission scored one and zero on every arm on the host and on the score arm in Harbor. The candidate suite passed 270 tests with six skips for later tasks.

## Accepted build

Both agents finished on the same seven-machine score task. Each final visible check contained five valid ratios. Neither agent beat the reference. The rule allows at most one ratio strictly above one per agent.

| Agent | Lowest ratio | Highest ratio | Wins | Result |
| --- | ---: | ---: | ---: | --- |
| Sol | 0.9535 | 0.9737 | 0 of 5 | Pass |
| Composer | 0.8193 | 0.8665 | 0 of 5 | Pass |

The accepted generator uses seven machines, 125 to 145 jobs, five families, setup times from 8 to 18 between families and predecessor probability 0.65. We verified the active source, inputs, references and checkpoints against the calibrated copy, rebuilt all 11 arms and compared the score task with the tested layout. The full suite passed 270 tests with six skips for later tasks. All development runs and agent checks are excluded from the main analysis.
