# How much does checking the final edit add?

Undoing edits at random with the same expected frequency recovered 80% of the gain from keeping the last qualifier on the original panel. Using the final pass check to choose which edits to undo added 0.351 points. This exploratory comparison uses the same frozen choices as the [message analysis](README.md). We chose the controls after seeing the retention results on all three panels.

| Panel | Rollback rate | Random rollback gain | Last qualifier gain | Difference | Difference across nine schedules |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 32.44% | 1.405 | 1.756 | +0.351 | +0.326 to +0.351 |
| Fresh routing | 38.74% | 0.836 | 1.046 | +0.210 | +0.201 to +0.212 |
| Fresh packing | 24.70% | 1.034 | 1.480 | +0.447 | +0.404 to +0.460 |

Gains compare expected grades against grading the final program as submitted, on a scale of 100. Differences use unrounded values. The first four numeric columns use validity alone at both decisions. The last column gives the minimum and maximum when each decision uses one of three fixed messages. All comparisons keep the message schedule the same on both sides.

## Matching the number and timing of rollbacks

Leave immediate submissions alone. Group edited paths by model, case, number of edits and the sequence of edits before the last one. All one-edit paths have the starter as backup. For two edits the backup is the first edit if it passed and the starter otherwise. Thus each group has a common backup.

Within each group, calculate the probability f that the final edit fails. The control returns to the backup with probability f independently of which final edit occurred. Retention returns to it exactly when the final edit fails. Both restore the same backup equally often in expectation within each group. The control needs the group's failure rate and earlier qualification information, so its gain cannot be attributed to completely uninformed rollback.

Let B be the backup grade, P the mean terminal grade among passes and F the mean among failures. The expected gain from retention is f(B - F). Random rollback gains f[B - (1 - f)P - fF]. Subtracting leaves

    f(1 - f)(P - F).

The difference is zero when every edit passes or every edit fails. Otherwise the backup grade cancels. The final check helps when passes have higher hidden grades than failures within the group. This compares two grading rules on fixed paths. It does not measure what would happen if we made a given program pass. The [tests](test_controls.py) recompute the difference from all pass/fail pairs.

## What if the grader can stop the agent?

A second control can force immediate submission of the current program before either action draw. It knows all hidden grades and action probabilities. At each second menu it takes the higher of the current grade and the best expected grade attainable by a message. At the first menu it compares the starter with the best expected continuation. It cannot see the next draw or undo an edit. The tests enumerate all 193 choices per model and case, counting equivalent rules separately.

| Panel | Best stopping and feedback | Last qualifier with validity alone | Last qualifier minus best stopping |
| --- | ---: | ---: | ---: |
| Original | 89.900 | 89.780 | -0.120 |
| Fresh routing | 99.427 | 99.468 | +0.041 |
| Fresh packing | 97.458 | 97.465 | +0.008 |

On the original panel an oracle with stopping rights beats retention under validity alone. On both new panels the differences favor retention by less than 0.05 points. The larger separation in the main analysis depends on the alternative having control over messages alone. Grading after an edit and stopping before an edit use different information and may have different costs. We did not measure those costs. The [full results](controls.json) include each original task and all nine schedules.
