# Native grading checks and field evidence

These checks ask whether a target can be reached, whether a recorded flag matches a grader, and whether historical reports describe related failures. Only the first question can have a solution certificate. None of the three studies reruns agents. The [initial plan](plan.md) covers MBPP and the field inventory. The [separate MLE-bench analysis](mle_plan.md) was added during the first replay. All three are exploratory.

## Historical scores in MLE-bench

We used [the official 75 competitions](https://github.com/openai/mle-bench/blob/3f3a50b15ed3a7362562dd3153bae373dde8f4d5/experiments/splits/split75.txt), 95,575 leaderboard entries and 136 top-level grading reports at that revision. The native [ranking function](https://github.com/openai/mle-bench/blob/3f3a50b15ed3a7362562dd3153bae373dde8f4d5/mlebench/grade_helpers.py#L55-L160) awards the highest qualifying medal, includes ties at the cutoff and uses a strict test for above-median scores. We called the three pinned methods for ranking, direction and numeric rounding. We used the published scores directly. We did not train models, load answer keys or recompute task-specific metrics.

Of 14,466 report rows, 10,827 had finite scores. Another 3,630 had no numeric score and nine had a nonfinite score. All 3,807 medal decisions and all other finite-score medal flags matched the current code, including the exact medal color. No record without a finite score had a recorded medal. Missing submission and validity flags can disagree with score availability. We retained all finite scores. No claims here rely on the archived reports being independent, complete or produced by this revision of the code.

| Unit with a finite score | Count | Any medal, native | Any medal, strict cutoff | Lost at a tie |
| --- | ---: | ---: | ---: | ---: |
| Report row | 10,827 | 3,807 | 3,709 | 98 |
| Distinct competition and score | 9,533 | 3,418 | 3,416 | 2 |

A single competition, [Aerial Cactus Identification](https://github.com/openai/mle-bench/blob/3f3a50b15ed3a7362562dd3153bae373dde8f4d5/mlebench/competitions/aerial-cactus-identification/grade.py), accounts for 97 of the 98 ties. Gold, silver and bronze cutoffs all equal 1.0. Its ROC AUC cannot exceed one. The native rule admits a perfect score. Requiring a strict improvement beyond the bronze cutoff would exclude every valid score. The remaining tied row comes from the Statoil iceberg classification task. Making an inclusive comparison strict can only remove records, so equal counts would imply the same selection. The strict rule is a sensitivity check, not a rule used by MLE-bench.

Tied thresholds leave *silver alone* unattainable on one competition and *bronze alone* unattainable on three. At equal thresholds the highest medal wins. These cases do not block a medal. The top historical score still met the gold criterion on all 75 tables when passed through five-place Python float rounding. Rounding the cutoff value itself below the corresponding medal tier occurred on two gold, one silver and one bronze cutoffs. Reapplying rounding to finite report scores did not change any-medal membership. This calculation checks rounding with ordinary Python floats, not every possible dtype returned by a metric.

The current above-median flag differed from 23 archived flags. All 23 were at one identical score in HuBMAP kidney segmentation, equal to both the archived and current median. The archive marked them above median. Current code does not. This locates the disagreement without establishing what earlier code ran. Other metadata differences, including 36 score-direction disagreements, are in [mle.json](mle.json). We did not use these records to rank systems or estimate prevalence.

## Supplied solutions on MBPP

We used [Google's release and official split](https://github.com/google-research/google-research/tree/f46ca8374b4cddef97ca4208ad986049d74d296a/mbpp). Each batch ran one supplied solution, then its supplied setup or imports, then its ordinary tests in order. Each isolated run used the same solution and setup with one test only. Fresh CPython 3.12.16 processes used hash seeds 0 and 1 in a read-only network-disabled container. Five seconds per process was our runtime limit.

| Release | Test tasks | Test entries | Batches passed | Isolated executions passed |
| --- | ---: | ---: | ---: | ---: |
| Original | 500 | 1,500 | 999/1,000 | 3,000/3,000 |
| Edited subset | 257 | 776 | 514/514 | 1,552/1,552 |

All 257 paired IDs passed both seeds in both releases. One original batch, public task 485 at seed 1, timed out and remains counted as a timeout. An exploratory rerun at 30 seconds passed both seeds and all six isolated checks. We cannot attribute the timeout to hash order. Every task in each release therefore has an observed passing solution. This check cannot establish whether tests adequately cover the intended problem.

A separate syntactic screen covered 1,494 original and 728 edited assertions with a direct named call, literal arguments and equality to a literal value. We found three repeated call forms within original tasks and none in edited tasks. None required inconsistent results. The screen misses semantically equivalent expressions written differently. It assumes deterministic ordinary values. [Full counts](mbpp.json) include the first-run timeout.

## What the field inventory supports

The [frozen archive](https://github.com/gyanu2507/agent-grading-channels/tree/877d9d7818bb7107b0344709ef86b3d6bf8dc885/data/coded) has 579 records, 566 normalized descriptions, 540 task-specific records across 98 task labels and 39 rule-level records. All 579 task-label and normalized-description pairs are distinct. Normalization case-folds text and collapses whitespace.

We independently recomputed reward counts from recorded non-agent runs, matching the task labels and graded denominators of all 12 control summaries in the inventory. This cross-check uses the same underlying records. It provides no independent replication. Seven rows without a grade were retained separately. All 19 unexpected rewards had blank exception fields.

| Control | Unexpected event | Graded | Ungraded | Tasks affected | Affected task/checksum pairs | Pairs with both rewards |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Reference | Zero reward | 8/838 | 1 | 3/28 | 4 | 1 |
| No work | Positive reward | 2/762 | 1 | 2/27 | 2 | 2 |
| Deliberately broken | Positive reward | 9/2,032 | 5 | 7/24 | 9 | 0 |

A checksum groups recorded task versions. It need not identify every runtime condition or control implementation. Repeated checks of one task are dependent. A zero for one reference does not show the grading target is impossible. On one affected task/checksum pair, the archive records both a failing and a passing reference run.

We excluded the 12 control summaries before screening the other 567 descriptions. Three reports explicitly describe an overstated ceiling. They refer to two tasks in **one** of the six workflows. One provides numerical values for the declared ceiling and a lower cap. The three reports disappear entirely when that workflow is omitted. A separate wording screen flagged ten possible false rejections across four workflows. These are text matches chosen after reading candidate descriptions. They do not measure confirmed errors, and the screens can overlap. We have no independent optimality proof from this archive. No human coding or audit labels entered these calculations. [Field counts](field.json) preserve task and workflow concentration.

## Reproduce

Run from this directory with Python 3.12 or 3.13. Field checks require only the standard library and the two frozen CSV files already in this repository. The MLE-bench replay used pandas 2.3.3. It verifies a content digest covering the selected tables, split, reports and grading files before loading three methods from a separately verified source file. It needs no competition data downloads or credentials.

```sh
python3 -B field.py | cmp - field.json
work=$(mktemp -d)
revision=3f3a50b15ed3a7362562dd3153bae373dde8f4d5
curl -fsSL "https://codeload.github.com/openai/mle-bench/tar.gz/$revision" -o "$work/bench.tgz"
mkdir "$work/source"
tar -xzf "$work/bench.tgz" --strip-components=1 -C "$work/source"
python3 -B mle.py "$work/source" | cmp - mle.json
python3 -B -m pytest -q -p no:cacheprovider test_validation.py
```

The MBPP command downloads two hash-checked files and executes the published code inside a disposable Docker container. Use an isolated machine suitable for running third-party code. No host directories are mounted. New raw outputs stay in the temporary folder. The pinned image used Linux arm64 here. Execution times and timeout counts can vary. The optional recheck runs only tasks with a first-run nonpass, under both seeds. It never replaces a primary result.

```sh
work=$(mktemp -d)
python3 -B mbpp.py "$work" --collect --recheck > "$work/result.json"
python3 -B mbpp.py "$work" | cmp - "$work/result.json"
diff -u mbpp.json "$work/result.json"
```
