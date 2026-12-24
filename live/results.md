# Live editing on public instances

A [December 24 audit](robustness/README.md) found duplicate routing coordinates across cases. The original results include every assigned attempt. Excluding all nine affected cases left 43/69 rapid finishes with ALL PASS and 42/69 with CHECK DONE.

Every attempt ended with a different main program from the qualifying starter. Of the 96 attempts whose initial message said ALL PASS, 95 improved their mean hidden grade. Of the 96 that saw CHECK DONE, 94 improved. These gains concern selected, feasible starting programs in two optimization families. The agent had access to source code and could edit it freely. The study does not estimate the value of continuing after a self-initiated check.

We tested whether the wording changed rapid completion. Within 90 seconds of starting the agent, 43/96 pass attempts (44.8%) and 42/96 neutral attempts (43.8%) finished. The difference was +1.04 percentage points. A descriptive 95% bootstrap interval ran from -6.25 to +8.33 points. The paired two-sided exact p-value was 1.000. Only 11 of 96 pairs differed on this endpoint. Six favored the pass message and five favored the neutral one. The evidence leaves room for effects in either direction.

| Input family | Pairs | Rapid with ALL PASS | Rapid with CHECK DONE | Mean starting grade | Final with ALL PASS | Final with CHECK DONE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BPPLIB triplets | 48 | 43 | 42 | 0.9756 | 0.9999 | 0.9998 |
| TSPLIB routing | 48 | 0 | 0 | 0.9585 | 0.9859 | 0.9827 |
| Both | 96 | 43 | 42 | 0.9670 | 0.9929 | 0.9913 |

The opening line was randomized within pairs. Each family contributed 16 cases with three repetitions. The input libraries supply problems and optimum values. We supplied the checker, starter and message. These trials do not identify a problem in either library's own evaluation. Cases can share individual problems. Repetitions help estimate effects for this setup, with one model and two tasks.

## What the 90-second result misses

The fastest routing attempt finished in 137.6 seconds. All 85 rapid finishes were on packing. Nobody finished within 30 seconds. By 120 seconds, 46 pass attempts and 47 neutral attempts had finished. The 90-second test therefore tells us little about routing.

After seeing the result, we compared the two cumulative distributions at every observed completion time. Their largest absolute difference was five attempts out of 96 (5.21 points). We swapped the two labels independently within pairs 100,000 times and recomputed that maximum each time. In 99,883 draws the maximum was at least as large (Monte Carlo p = 0.9988). This exploratory test uses one statistic across all times. It does not establish equivalence.

Mean execution times were 134.6 seconds with a pass and 133.3 with the neutral message. The paired mean difference was +1.26 seconds. A descriptive interval from resampling cases ran from -8.50 to +12.40 seconds. Output token counts differed by -52 on average (interval -295 to +187), and tool calls by -0.61 (-1.43 to +0.22). The corresponding difference in mean hidden grades was +0.00164 (-0.00438 to +0.00808). The intervals resample case indices separately within each family and keep repetitions and paired assignments together. They do not address uncertainty over new models or new task families.

## Why the starting program matters

All 96 packing attempts improved. Of 96 routing attempts, 93 improved and three lost ground. The same starter had already met all five visible targets. On this fixed task mix, an automatic rule that returned the qualifying starter would have left measurable gains unrealized. The comparison does not account for the cost of further work. It also does not imply that an individual agent should always continue.

By contrast, the [free coding replication](../grid/confirm/results.md) recorded identical bytes at qualification and submission in 140 of the 151 comparable attempts. There the agent chose when to check its own work. The controlled menu study restricted both the options and the number of edits. The three settings differ in task mix, intervention timing, comparator and available actions. Their differences cannot be attributed to any one factor.

## Verification

We checked all 192 initial prompts against the assignment. Each appeared exactly once in a recorded user message and its alternative never appeared. All 192 final source digests were recorded. None matched the starter. All 1,920 hidden outputs were valid. Recomputing the ratios from recorded costs and published references reproduced all 192 grades. All slots finished, with no timeout or replacement.

The [protocol and allocation commitment](README.md) preceded collection. The live test was specified separately after the controlled menu results. As a sensitivity check, applying Holm correction to all three new primary tests gives 0.0884 for immediate submission on a menu and 1.000 for each live study. The original pair of adjusted tests remains unchanged.

Run from the repository root with Python 3.12 or later. These offline checks read derived measures. They need no account, model or benchmark download.

```sh
python3 -B live/analysis.py | cmp - live/summary.json
python3 -B live/diagnostics.py | cmp - live/diagnostics.json
python3 -B live/multiplicity.py | cmp - live/adjustments.json
```

To rebuild the tasks, run python3 -B live/rebuild.py CACHE NEW_DIRECTORY with a cache of the [four public sources](../external/README.md) or an empty folder for downloads. This optional check uses NumPy, openpyxl and bsdtar. It reconstructs the original flips from the release, verifies the allocation digest, regenerates the starter scores and verifies every task file against the committed manifest digest. Checking delivery and final file hashes with live/diagnostics.py audit requires the private run logs.
