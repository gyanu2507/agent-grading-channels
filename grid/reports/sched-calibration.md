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
