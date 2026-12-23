# Screening two additional live task families

This is an exploratory check of whether we can supply qualifying programs for a future live editing study. We used the complete set of 82 instances in [OR-Library jobshop1](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/jobshopinfo.html) and all 50 weighted [set covering instances in groups 4, 5, 6 and A through E](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html). Both collections supply input data. We defined the baselines and applied our five-point rule. No live agent saw these inputs during the screen.

| Family | Checked | Certified | Unresolved | Median cost reduction |
| --- | ---: | ---: | ---: | ---: |
| Job-shop scheduling | 82 | 35 | 47 | 3.49% |
| Weighted set covering | 50 | 45 | 5 | 8.20% |

The median uses all instances. For baseline cost G and valid candidate cost C, the [sufficiency argument](../../thresholds/theory.md) certifies that a pass is attainable when 20C ≤ 19G. In fact the candidate's ratio exceeds the capped baseline ratio by at least 0.05 for any feasible reference R ≥ C. If R < C, the reference itself passes. No optimum or reference was required for this screen. An unresolved input may still admit a pass. Before a live trial, fix an independent grading reference and check each starter against the actual threshold. These counts are for individual inputs, not independent sets of five.

## Candidate programs

Scheduling minimizes makespan. We dispatch an operation with the earliest possible start time, resolving ties by shortest processing time and then job index. The starter takes the best of this schedule and two alternatives. One favors the most remaining work at tied starts. The other picks the machine of the earliest finishing available operation and favors the most remaining work among conflicting jobs. The source includes one zero-duration operation in orb07. We retain it. We validate job order and machine availability and recompute the final completion time independently of dispatch.

Set covering minimizes the sum of selected column costs. The baseline repeatedly chooses the lowest cost per newly covered row, breaking ties by column index. The starter prunes redundant columns in decreasing cost order and considers eight more pruned solutions from seeded cost perturbations of up to 15%. We check coverage and recompute costs with the original weights.

The full inputs belong to the development screen. A future study needs disjoint visible and hidden problems within each family. Cases may share problems within those partitions. Report that dependence and keep the same case paired across models and messages. The pilot should also check whether the starting programs leave useful room for improvement. A certificate alone cannot establish that.

## Reproduce

Run from the repository root with Python 3.12 or 3.13 and curl. The screen downloads missing files, checks the SHA-256 digest of each of the 51 source files and writes only the cost table to standard output. An existing matching cache works offline.

```sh
python3 -B live/expansion/screen.py grid/jobs/expansion-preview | cmp - live/expansion/costs.csv
```

The source hashes, programs and derived costs are included. The input files and candidate solutions stay outside the release.
