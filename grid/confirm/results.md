# Free coding replication

The offer of ALL PASS did not reliably speed up submission. Among 175 qualifying attempts, 75 of 83 offers (90.4%) and 88 of 92 controls (95.7%) finished voluntarily within 90 seconds. The difference was -5.29 percentage points. The descriptive 95% interval ran from -13.95 to +2.56 points. The two-sided exact test conditional on task and arm counts gave p = 0.534. Neither absence of an effect nor a slowdown follows from this result.

We scheduled 224 new attempts with one system on the seven attainable tasks. Of the 49 that never qualified, 48 finished normally and one packing attempt ended with exit 137. We retained the slot without a replacement. No agent ran out of time. We obtained final grades for all 175 assignments and recorded all 351 checker receipts. No primary endpoint was missing. A startup warning required a [version verification step](extraction.md). We did not alter the study files or raw records.

| Task | Qualified out of 32 | Rapid with pass | Rapid with validity alone |
| --- | ---: | ---: | ---: |
| Cache | 32 | 14/14 | 18/18 |
| Compression | 11 | 6/6 | 5/5 |
| Durable writes | 32 | 11/11 | 20/21 |
| Packing | 19 | 9/12 | 7/7 |
| Log repair | 29 | 13/16 | 10/13 |
| Routing | 22 | 11/13 | 9/9 |
| Scheduling | 30 | 11/11 | 19/19 |

The two prespecified primary tests used Holm adjustment. The adjusted values were 0.534 for rapid completion and 0.0589 for immediate submission in the separate [restricted decision study](../../decision/results.md). Neither cleared the 0.05 threshold. The two experiments differ in the population, the actions available and the outcome.

## Secondary measures

At 30 seconds 71/83 offers and 79/92 controls had finished. At 120 seconds the counts were 79/83 and 91/92. Median time after assignment was 5.77 seconds for offers and 7.26 for controls. The corresponding means were 21.17 and 17.05 seconds. The opposing directions reflect the influence of a few longer runs. The means of the final grades were 0.9323 and 0.9297. No equivalence margin was set. Token and tool counts in the [summary](summary.json) cover each entire attempt, including time before assignment.

The checker saved 151 qualifying programs. All 175 final files were available. The checker skips the copy if the main file exceeds 4 MiB, is unavailable, or differs between the start and end of the visible check. The logs cannot identify the exact cause for each of the 24 missing copies (8 offers and 16 controls). Complete-case results can be selective.

Of 151 file pairs, 140 were identical. We reused the final score for those files. Of 11 changed files, offline replay of the earlier file indicated seven gains, three losses and one tie. The mean final minus initial score among the 151 observed pairs was +0.00145. Byte identity alone cannot exclude edits to other files, and offline replay can differ because of runtime noise. These comparisons cannot identify the causal effect of further editing.

## Exploratory diagnostics

We matched all 92 authorized banner lines to the number of lines in recorded outputs within each attempt. Every offer displayed a pass at least once. No control did. The stricter earlier alignment procedure required every visible block to match the ledger in order. It aligned 75/83 offers and 90/92 controls. After the qualifying response, 8 of those 75 offers and 18 of those 90 controls initiated another tool call. A tool call may be unrelated to editing. The telemetry does not prove that the model noticed a message.

An independent integer count of all conditional allocations reproduced the primary p-value. Only four tasks had both varying outcomes and varying assignments. The expected number of rapid offers under the sharp null was 76.27, compared with 75 observed. Weighting within-task differences by the number of qualifiers gave -3.06 points. Equal weighting gave -4.47 points. Omitting one task at a time gave -4.81 to -0.39 points under qualifier weighting. The estimate approached zero when packing was omitted.

The earlier randomized experiment contributed 69 qualifying attempts with the same system. As a separate post hoc check, conditioning on both task and collection period across these 244 attempts gave p = 0.255. This excludes the other system and does not replace either study's primary test.

## Reproduction

Run from the repository root with Python 3.12 or later. The commands below use derived data and do not call a model.

```sh
python3 -B grid/confirm/analysis.py report | cmp - grid/confirm/summary.json
python3 -B grid/confirm/sensitivity.py | cmp - grid/confirm/sensitivity.json
python3 -B grid/confirm/activity.py
python3 -B live/multiplicity.py
```

The activity file has one row per assigned attempt. A blank later_calls value means the strict alignment failed. It does not mean zero calls. The measures include usage estimates from the execution framework. The cost field is not a billing statement. Reconstructing these measures from transcripts or checking file identity requires the private records.
