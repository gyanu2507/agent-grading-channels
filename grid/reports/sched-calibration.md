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

The 24 scheduling tests and the difference check for 11 arms passed. Both controls passed on every arm on the host. Harbor scored the oracle at 1.0 and the empty submission at zero on the score task. The five displayed greedy ratios matched calibration. The candidate suite passed 270 tests with six skips for later tasks. The agent gate is pending.
