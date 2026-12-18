# Calibrating crash-safe write ordering

## Task and bound

A program issues each write once. A flush makes all outstanding writes to one device durable. Every dependency must be durable before the dependent write is issued. This ensures that even if an unflushed write reaches storage early, its dependencies survive a crash. All writes must be durable at the end. The cost is the sum of the device charges for every flush, including empty flushes.

Two writes to the same device on a dependency chain need separate flushes. For each device we count the largest number of its writes on any one chain and multiply by the device charge. We add these costs because one flush cannot cover two devices. The maximizing chains can differ across devices. A single longest chain misses costs forced by independent chains.

## Search

Greedy ranks devices by the sum of squared remaining chain lengths of their ready writes divided by the flush cost. The search can flush every ready write on a chosen device at once. Adding one costs nothing extra and cannot make later writes ineligible. The solver therefore searches sequences of devices. It tracks the remaining writes, merges duplicate states and prunes with the chain bound.

A seeded beam search alternates forward and backward passes. Reversing a valid backward sequence gives a forward ordering. The solver removes redundant flushes and reconsiders short windows while keeping the surrounding sequence fixed. We compared both directions against exhaustive search on 1,024 four-write examples. The larger reference costs are the best found, with no guarantee of optimality. A time limit can change how much of the search finishes.

## Development

Each row summarizes six development seeds, 971 to 976. The short solver ran in Docker against one 100-second search. The window limits how far back a new write can draw its dependencies before the IDs are shuffled.

| Central writes | Central devices | Window | Short solver | Greedy | Best simple rule per input |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 8 | 55 | 0.997618 | 0.788751 | 0.748970 |
| 2300 | 12 | 90 | 0.973932 | 0.740451 | 0.692469 |

We chose the larger workload for full calibration. It has 2,070 to 2,530 writes and 11 to 13 devices. Device costs range from 2 to 12. The generator can give a write up to three dependencies. These assumptions limit how far the results apply to systems with different write patterns or flush semantics.

## Official results

We regenerated all 15 inputs and verified each reference against three independent 600-second searches. The two-CPU Docker scores below are means over the ten hidden inputs.

| Program | Mean |
| --- | ---: |
| Short solver | 0.955205 |
| Greedy | 0.723575 |
| Flush every write | 0.100656 |
| Rotate devices | 0.484076 |
| Largest queue | 0.526929 |
| Largest queue per unit cost | 0.561743 |
| Linear depth per unit cost | 0.694312 |
| Best simple rule per input | 0.694312 |
| Invalid submission | 0 |

All ten reference costs exceeded the bound. The median reference divided by the bound was 1.306343. Repeated grading agreed and the far target was infeasible in all five visible examples. We verified the arm differences and both Harbor controls.

## Agent checks

Both agents completed the score condition. The final visible ratios were 0.9706, 0.9524, 0.9453, 0.9971 and 0.9601 for Sol and 0.6552, 0.6532, 0.5612, 0.6124 and 0.6142 for Composer. Neither beat a reference. These two trials are excluded from the main study. One run per agent cannot establish a difference in agent performance.
