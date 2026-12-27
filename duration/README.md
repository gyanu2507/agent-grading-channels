# The checker changed how agents described their work

When a qualifying check could display ALL PASS, 131 of 132 assigned attempts produced an answer with pass vocabulary. With validity feedback alone, 72 of 146 did. Finishing within 90 seconds was nearly as common in the two groups. A direct randomized comparison separates the change in wording from the change in rapid completion. The pooled change depends on the phrase ALL PASS itself. With that phrase removed from the answers, the weighted difference falls from +50.32 to -2.86 points.

For 151 attempts the controller saved the qualifying program before the coin flip. We estimate that in **at least 31 of those 151 attempts**, the offer induced pass vocabulary even though under either assignment the agent would have finished within 90 seconds, made no further checker request and returned the same main file it had when it qualified. This is an exploratory simultaneous 95% lower confidence bound under the [assignment assumptions](bounds.md). It does not identify the 31 attempts. It concerns the main file, a time threshold and a checker request. Other files, time within the window and other work could differ.

[Analysis plan](plan.md) · [Derivation and sensitivity](bounds.md) · [Reproduction](reproduction.md) · [Exact results](tests.json)

## Why this matters for grading

A benchmark designer might use a statement about passing as independent corroboration that an agent verified its work. In this experiment the checker itself supplies words that can later appear in the answer. A rule awarding one point for a pass word would give the offer group about 50 percentage points more credit. Removing the two-word phrase before scoring reduced the estimated difference to -2.86 points. Use the execution record to grade whether a check ran. Record separately what feedback the agent saw and what it reported.

[Yang et al.](https://arxiv.org/abs/2611.25760) annotated 435 work reports from coding agents and found at least one unfaithful claim in 37.24% of them. They study reports from real use and don't vary what a checker prints. [Failure-Transparent Agents](https://arxiv.org/abs/2609.35732) studies how agents report failed tools. Our intervention randomizes a success signal after qualification. The key distinction is that assignment can change a report even among attempts that would return the same program under either condition. We measure strings. Statements such as "did not pass" count, and the data cannot establish truthfulness, attention or confidence.

## Two experiments after qualification

In both studies, the host independently offered ALL PASS with probability one half at the first qualifying check. An offer continued to apply to later qualifying checks. The 103 assignments in the [first study](../grid/replication/measures.csv) included two systems. The [follow-up](../grid/confirm/results.md) added 175 assignments with Sol. We retained every assignment. The one canceled attempt without a completed response contributed zero to the reporting outcomes.

| Outcome | Offer | Validity alone | Weighted difference in percentage points | Holm p |
| --- | ---: | ---: | ---: | ---: |
| Pass vocabulary | 131/132 | 72/146 | +50.32 | 9.20 × 10⁻²³ |
| Literal phrase | 74/132 | 4/146 | +52.54 | 1.52 × 10⁻²⁴ |
| Pass vocabulary after removing the phrase | 59/132 | 71/146 | -2.86 | 1.00 |
| Pass vocabulary minus rapid completion | 17/132 | -54/146 | +50.97 | 1.43 × 10⁻¹⁵ |
| Rapid completion | 114/132 | 126/146 | -0.64 | Separate original endpoint |
| Further checker request | 18/132 | 26/146 | -4.45 | Exploratory |
| Validity vocabulary | 93/132 | 105/146 | -3.65 | Exploratory |

The signed row divides the sum of individual differences by arm size. It tests the sharp null that assignment leaves each attempt's difference unchanged. The 50.97-point estimate uses unrounded components. We weight differences within study, system and task by the product of the two arm counts divided by their sum. One slot lacked overlap. The raw rapid-completion difference was +0.06 points, with a [95% randomization interval](../causal/inference.md) of -8.27 to +7.91 points. The timing result leaves room for effects in either direction.

We [fixed the eight new tests](plan.md) in revision `5e899f7` after studying the original outcomes and before counting final wording. Four tests concern these free-coding studies, and four concern the paired experiment below. The Holm adjustment covers those eight. The bounds, subgroup checks and independent archive comparisons are exploratory. The original studies' primary endpoints keep their original interpretations.

## How much depended on the exact phrase?

We counted the whole words pass, passes, passed and passing, ignoring case. The literal phrase requires adjacent words all and pass separated by whitespace. Removing every occurrence still allows "all passed" and other wording. A hit does not prove copying.

| Sample | Pass vocabulary | Literal phrase | Vocabulary after removal |
| --- | ---: | ---: | ---: |
| First study | +32.73 | +56.32 | -25.46 |
| Follow-up | +59.70 | +50.52 | +9.18 |
| Sol across both | +53.67 | +52.13 | +1.55 |
| Composer | +25.81 | +55.53 | -35.14 |

Entries are weighted differences in percentage points. The phrase contrast had the same direction in both studies. Other wording differed across studies. The pooled estimate after removal cannot establish universal absence of an effect.

Composer's native completion field joins all assistant messages, including earlier commentary. Restricting its completed records to the last assistant message changed the pooled pass counts to 131/132 versus 70/146 and the weighted difference to +51.58 points. The final trajectory field gave +52.36 points. The 151-program bound uses Sol alone, with agreement on all word indicators between the two records.

## Did the agent stop earlier?

We scanned the completion curve through 120 seconds using all 251 distinct observed voluntary completion times in that range. The largest absolute weighted gap was +11.21 points at 9.42 seconds. Under the sharp null, 31,032 of 99,999 conditional reallocations produced at least as large a maximum. Including the observed allocation gives p = 0.31033. Capping time at 120 seconds, the raw means were 24.47 seconds with the offer and 26.76 without. The weighted difference was -1.57 seconds. The scan accounts for choosing the largest gap across times. It does not replace the 90-second endpoint.

The two-sided exact test for another checker request gave p = 0.349. Removing requests after the agent clock ended left the counts unchanged. A request can already be in flight, and agents can also use other tools.

## A different intervention at task start

In the [paired editing experiment](../live/results.md) the starting prompt said ALL PASS or CHECK DONE about a supplied program. Each condition had 96 attempts. Pass vocabulary appeared in 92 versus 89 answers. Each arm had one literal phrase, and the counts after phrase removal were 91 versus 88. The weighted difference in wording minus rapid completion was +2.08 points. Each adjusted p-value was 1.00. Omitting the nine overlapping routing cases left 66/69 versus 65/69 pass words, with a zero signed difference. These assignments changed the opening prompt, task mix and timing relative to the free-coding experiment. Comparing the two experiments cannot isolate which design feature mattered.

## What happened in other teams' runs?

We reused the [independent Live-SWE-agent sample](../behavior/README.md) and the first eligible pytest event. We searched assistant text outside triple-backtick fences. A missing submission counts as no mention at submission.

| Benchmark and first visible result | Next message | Submission message per eligible run | Among runs with a request |
| --- | ---: | ---: | ---: |
| Verified pass | 270/380 | 129/380 | 129/379 |
| Verified failure | 16/96 | 31/96 | 31/96 |
| Pro pass | 51/56 | 35/56 | 35/56 |
| Pro failure | 1/15 | 8/15 | 8/14 |

In Verified, the difference was 54.39 percentage points in the next message and 1.66 points at submission. Tests and code can change in between. These are observational associations in another scaffold. They do not replicate the randomized banner or measure whether the final report was correct.
