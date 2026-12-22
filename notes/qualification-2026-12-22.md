# What a visible pass predicted on the fixed hidden inputs

December 22, 2026. Exploratory analysis of the 192 follow-up slots. The stopping outcomes, grades and timing comparisons were already known. Neither the hidden threshold analysis nor the replay was preregistered. We chose the ceiling replay after finding the discrepancy on signal fitting. No new agent runs enter this analysis.

## Applying the same rule on hidden inputs

The host required all five visible scores to reach the greedy baseline plus 0.05. We reran the original greedy program on all 120 inputs across eight tasks. All 40 visible targets matched the host settings, and the ten hidden greedy scores for each task reproduced its frozen calibration mean. We applied the same threshold construction to the recorded final programs. For a valid result, divide the reference cost by the submitted cost and compare that ratio with the smaller of one and the greedy ratio, plus 0.05. An invalid result fails.

The visible checker uses five inputs. Requiring success on ten hidden inputs would make the hidden test stricter by construction. For a program that meets k of the ten hidden targets, the fraction of five-input subsets it passes is C(k,5) divided by C(10,5). A submission that clears nine of ten passes half of the 252 subsets. We average these fractions over graded submissions. The subsets overlap and are not independent observations.

| Group | Graded | All ten | Per-input successes | Mean five-input fraction |
| --- | ---: | ---: | ---: | ---: |
| Qualified | 101 | 84 | 979/1,010 | 89.3% |
| Offered a message | 48 | 38 | 466/480 | 87.6% |
| Control | 53 | 46 | 513/530 | 90.9% |
| Never qualified, graded | 83 | 27 | 381/830 | 36.2% |

Offer and control partition the qualified row. Two assigned attempts lack a grade. Including both at the lowest or highest possible fraction bounds the full qualified mean between 87.6% and 89.5%. Those bounds address missingness alone. Omitting one task at a time gives observed qualified means of 87.9% to 90.9%. Among the 83 other graded attempts, five had no recorded request. The remaining 78 averaged 36.6%. The six service failures contribute no grades.

## Why signal fitting matters

No fitting attempt qualified, although 21 of its 23 graded submissions cleared all ten hidden targets. Two of the five visible thresholds exceeded one. Even a program matching every visible reference would have failed. At first we left open whether a program could beat the reference. A [subsequent exhaustive search](../paper/feasibility/README.md) confirmed that both references were optimal. Inputs 3 and 4 required costs at most 302 and 304, but their minima were 308 and 320. No valid program could qualify on this task.

We replayed each recorded vector with every cutoff capped at one. We required all five conditions to hold on a single request. The replay includes 356 requests during execution and excludes 11 after timeout and five from earlier invocations.

| Task | Attempts with an in-time request | Original passes | Passes under ceiling |
| --- | ---: | ---: | ---: |
| Cache replacement | 24 | 24 | 24 |
| Compression | 21 | 6 | 6 |
| Durable writes | 23 | 10 | 10 |
| Signal fitting | 21 | 0 | 20 |
| Packing | 22 | 16 | 16 |
| Log repair | 23 | 15 | 15 |
| Routing | 23 | 19 | 19 |
| Scheduling | 24 | 13 | 13 |

None of the 37 fitting requests during execution reached either above-reference target. Capping the thresholds left every other task unchanged. This diagnostic answers what the same requests would have returned. It cannot tell us how a live intervention would affect later choices. The original 103 assignments remain the sole randomized sample.

A practical calibration test is to feed each task's reference costs through the eligibility predicate before running agents. If the reference fails, record which inputs require a better solution and whether this is intended. Also check that the baseline and reference have comparable headroom on visible and hidden inputs.

## Which program was graded?

Of 103 assigned attempts, 21 made at least one subsequent in-time check. In 17, a later objective vector differed from the first qualifying vector. A subsequent check can be automatic, and agents may edit without checking. The first qualifying program was not separately graded. Future work could preserve the qualifying program before the reply and grade that snapshot alongside the final program.

These associations mix tasks and systems. Qualification depends on progress and use of the checker. A difference between qualifiers and other attempts cannot estimate the causal effect of receiving a pass message.

## Reproduction

Run from the repository root with the standard library.

~~~sh
python3 -B paper/transfer.py
~~~

The analysis joins the original measures to [threshold counts](../grid/replication/transfer.csv) and [replay indicators](../grid/replication/visible-replay.csv) by system, task and attempt. A blank hidden count means a missing grade. A blank repeat count means the run was never assigned. A zero is an observed count. The replay columns above_reference and above_met count above-reference targets and how many were ever met individually. The original and capped flags require all five inputs to pass together.

The following checks require the original private tasks, ledgers and trial directories. Neither script runs an agent or executes its submission.

~~~sh
grid/.venv/bin/python -B grid/tools/transfer.py > grid/jobs/recomputed-transfer.csv
cmp grid/jobs/recomputed-transfer.csv grid/replication/transfer.csv
grid/.venv/bin/python -B grid/tools/visible_replay.py > grid/jobs/recomputed-replay.csv
cmp grid/jobs/recomputed-replay.csv grid/replication/visible-replay.csv
~~~
