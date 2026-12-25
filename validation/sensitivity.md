# How many deletions can change the winner?

Removing all 28 revised tasks leaves the same submission first. Removing three particular tasks together changes first place. We checked all 28 singletons, 378 pairs and 3,276 triples. Exactly one triple dislodges the leader. None of the smaller sets does, and none of these sets ties first place.

| Submission | Total on 89 tasks | filter-js-from-html | sam-cell-seg | torch-tensor-parallelism | Mean on remaining 86 |
| --- | ---: | ---: | ---: | ---: | ---: |
| vix__claude-opus-4-7 | 80.0 | 1 | 1 | 1 | 89.53% |
| JJAgent__Multiple | 77.5 | 0 | 0 | 0.3 | 89.77% |

The gap changes from +2.5 task units to -0.2. The final margin is only 0.23 percentage points before rounding each endpoint. This is one possible decision under a stress test. It offers no reason to exclude these particular tasks or to treat the two systems as distinguishable on future attempts.

All checks here are exploratory. They use observed grades, equal task weights and the same deletion across submissions. [Reproduce the example](scorecard.csv) with the standalone [checker](leader.py).

```sh
python3 -B validation/leader.py validation/scorecard.csv
```

For another benchmark, supply a UTF-8 CSV with columns `item,disputed` followed by one column per system. Use distinct item IDs, mark eligible deletions with 1 and fixed rows with 0, and enter complete scores between 0 and 1 as decimals or fractions. The checker requires one initial winner. A null minimum rules out a strict loss under any permitted deletion. A tie may still be possible. A witness names a system that overtakes the winner. Another system could finish even higher.

## How unusual is the overlap with the revised set?

We then searched all 113,564 triples on the 89-task scorecard. Only two dislodge the leader. Both include `filter-js-from-html` and `sam-cell-seg`. The third task is either `torch-tensor-parallelism` or `video-processing`. Two other triples tie for first. The maintainers' 28 tasks contain one of the two strict-loss triples.

Exactly 4.93% of all size-28 sets contain at least one such triple. To count them, require both common tasks, then exclude draws missing both alternatives. The fraction is (28/89)(27/88)[1 - (61/87)(60/86)]. This is a descriptive reference for a question chosen after seeing the triple. It is neither a significance test nor the chance of changing the winner by dropping all 28. Dropping additional tasks can restore an earlier ordering.

## Exact pairwise bound

The descending-contribution calculation is established. [Decision Reliability Profiles](https://www.mdpi.com/1999-4893/19/8/676) discusses its use for additive comparisons and prior benchmark deletion work. Our application restricts the eligible changes to items identified independently and requires a strict reversal. We also enumerate small common masks and measure recurrence on separate attempts.

For a pair initially ordered A above B let G be the positive difference of their summed scores. Each eligible task contributes d = score(A) minus score(B). After a common deletion D, the sign of the new difference is the sign of G minus the sum of d over D because the remaining denominator is shared and positive.

For a budget of at most k removals, take the k largest positive contributions, or all positive contributions if fewer exist. Replacing a selected contribution by a larger one cannot lower the sum. Including a nonpositive contribution cannot improve it. The first prefix sum strictly above G is therefore the minimum needed to reverse the pair. Equality gives a tie. To test first place, minimize that count across challengers. The witness for the minimizing challenger is one common mask for every system. This argument does not optimize simultaneous reversals of multiple pairs.

* Among 2,199 distinct Terminal-Bench pairs, 1,855 cannot reverse under any subset of the 28 tasks, 344 can and 64 need only one deletion. Three challengers can overtake the leader. Their minimum budgets are 3, 10 and 11. Each count allows a different subset.
* On all 14,042 MMLU questions, no subset of the 36 no-answer items can reverse any of the 253 pairs. Expanding eligibility to all 337 matched explicit defects makes three pairs vulnerable at budgets of 6, 13 and 23. None involve the leader. Removing all 337 reverses zero pairs. Applying the 33 unambiguous key changes also reverses zero pairs.

The bound assumes fixed grades for retained tasks. Reruns, changed instructions, rescoring, unequal task weighting and system-specific omissions are different operations. The public 2.1 release uses a different roster and new outcomes.

## Sensitivity to records and scoring

| Archive rule | Submissions | Initially distinct pairs | Reversed | Gaps at least 0.5 points both ways | Winner changes |
| --- | ---: | ---: | ---: | ---: | --- |
| Complete job reports | 67 | 2,199 | 100 | 71 | No |
| Treat a pass listed with an exception as a failure | 67 | 2,196 | 85 | 64 | Yes |
| Merge the two Windows task spellings | 72 | 2,543 | 123 | 85 | No |
| Recover two missing reports from individual trials | 69 | 2,333 | 105 | 75 | No |
| Recover both reports and merge the spellings | 74 | 2,687 | 129 | 89 | No |

The exception rule changes the deletion result for first place. Under that rule the same original leader falls behind JJAgent__Multiple. Exception overlap alone cannot tell us which trial outcomes should count.

## Does difficulty explain the difference?

We ordered the 67 submission names by SHA-256 and alternated them between folds. One fold supplied mean pass rates for matching. The other supplied the rankings. Matching pairs a revised task with an unchanged task without replacement. We maximize the number of pairs within a limit on pass-rate gaps, then minimize the sum of absolute gaps. The sorted dynamic program suffices because uncrossing two pairs preserves the limit and cannot increase total absolute distance. We test it against exhaustive small examples.

| Largest training gap | Test submissions | Task pairs | Test pass gap in points | Reversals dropping revised tasks | Dropping controls | Mixed masks at least as large / 2,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 points | 33 | 21 | +2.11 | 26 | 14 | 106 |
| 5 points | 34 | 22 | -4.87 | 16 | 8 | 1,205 |
| 10 points | 33 | 22 | +2.51 | 29 | 11 | 15 |
| 10 points | 34 | 24 | -5.21 | 17 | 16 | 1,320 |

Each mixed mask drops one member of every matched pair by a fair coin (seed 251227). Unmatched tasks remain. Gaps are revised minus control. Some revised tasks have no close control. Difficulty balance on the training submissions does not carry over exactly. Systems in opposite folds may share a model. In one fold many mixed masks produce as many reversals as the revised set. The simple uniform comparison cannot isolate an effect of revision status.

## Do the same comparisons reverse twice?

We kept 64 submissions with at least four named trials on every task. For each of 500 partitions we randomly sampled four attempts per cell without replacement, assigning two to each half. We calculated the ordering before and after deletion separately in each half. A repeat requires the same ordered pair to reverse strictly in both halves. We used the same mask across halves, with a fresh uniform mask of size 28 per partition for the control. Trial sampling and mask selection have separate seeds, 251228 and 251229.

| Removed | Mean reversals per half | Mean same-direction repeats per partition | Mean opposite-direction repeats | Fraction recurring |
| --- | ---: | ---: | ---: | ---: |
| Revised tasks | 91.64 | 30.85 | 1.06 | 33.7% |
| Uniform control | 54.81 | 9.29 | 0.79 | 16.9% |

The fraction counts each shared reversal twice and divides by all reversal events in both halves across partitions. Revised deletions produced more repeats in 498 partitions and tied once. Reusing the same finite trials across splits means these counts do not describe 500 independent experiments.

Reusing the four matched task lists above on the corresponding eligible test submissions (32 in each fold) gave 4.55 vs 1.91, 2.15 vs 1.12, 5.89 vs 1.76 and 2.14 vs 1.74 same-direction repeats per partition, in table order. Dropping revised tasks produced more repeats in each comparison. The size of that difference depends on the fold. This calculation assumes exchangeability of attempts within a cell and does not address changes across dates, environments or agent versions.
