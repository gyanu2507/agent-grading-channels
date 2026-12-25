# When does a benchmark revision change the decision?

The Terminal-Bench maintainers' version comparison changes the winner among their 14 example configurations. On MMLU, even the most unfavorable choice of which of 36 questions with no correct answer to drop cannot reverse a single pair in our full 23-model archive. Both results depend on the systems, items and scoring rules being compared.

The [protocol](protocol.md) and [source selection](selection.json) went public in revision `f315a95` before we computed the contrasts. We already knew the release summary. These are our analyses of independent teams' annotations, revisions and archived outcomes. They provide no new randomized evidence about whether a pass message changes agent behavior. No outside team replicated our analysis.

[Reproduction instructions](reproduction.md) · [Sensitivity checks and exact bounds](sensitivity.md)

## What independent evidence can establish

[Termination Lag](https://arxiv.org/abs/2611.14960) measures work after the first correct patch. [Done, But Still Working](https://arxiv.org/abs/2611.22901) replays earlier stopping decisions and finds that a cost saving can coexist with uncertainty about preserved quality. These studies address the consequences of continuing. Our randomized experiments change what feedback agents see. The archives here hold responses fixed or compare released scores. Neither design in this directory identifies a causal effect of showing a pass message.

## What changed in a public release?

The [Terminal-Bench 2.1 release](https://www.tbench.ai/news/terminal-bench-2-1) revised 28 of 89 tasks. We compared the displayed endpoints in its [published chart data](https://github.com/harbor-framework/terminal-bench-docs/blob/0e45024155b459d1d50fb84f4733e30257bcb9a8/components/terminal-bench-2-1-charts.tsx). Eleven of 91 pairs changed order. Every reversal has a gap of at least 0.5 percentage points on both sides. The sample has no ties. Twelve systems gained and two lost, with a mean gain of 4.76 points. The separate task chart has 16 gains, 11 losses and one tie. Three tasks moved from zero to a positive score. The mean task change was +14.03 points.

| Comparison | 2.0 accuracy | 2.1 accuracy |
| --- | ---: | ---: |
| GPT-5.4 with Codex CLI | 76.0% | 77.3% |
| GPT-5.3-Codex with Codex CLI | 73.3% | 79.1% |
| GPT-5.3-Codex with Terminus 2 | 64.7% | 68.5% |
| Gemini 3.1 Pro with Terminus 2 | 63.0% | 70.7% |

The first two rows swap first place. In an exploratory comparison limited to the seven Terminus 2 entries, only one of 21 pairs reverses, again changing the winner (last two rows). Holding the model name fixed instead, two of seven harness comparisons reverse. Gemini 3 Flash with Gemini CLI goes from 4.3 points behind Terminus 2 to 2.7 ahead. Opus 4.6 with Claude Code goes from 4.9 behind to 6.3 ahead.

These are displayed scores for a selected roster. Three published system deltas differ from endpoint subtraction by 0.1 point. We used the endpoints throughout. The chart cannot separate sampling variation, changes in executions or environments, and individual task fixes. It gives no paired uncertainty for the reversals.

## What if we hold the attempts fixed?

On [archived Terminal-Bench 2.0 jobs](https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/tree/572b2614be2c0cb2527e14f5b1e4026f1072e6c1/submissions/terminal-bench/2.0), we dropped the same 28 task IDs and kept the other 61 grades fixed. We averaged success within each task, then weighted tasks equally. The 67 complete submissions contributed 29,220 attempts. This question differs from what happens when maintainers fix tasks and rerun systems.

* Of 2,199 pairs initially distinct, 100 reversed and 18 tied. All 12 initial ties split. First place stayed the same. Seventy-one reversals had margins of at least 0.5 points on both sides.
* Removing 28 tasks uniformly at random, with the same mask for every submission, reversed 61.65 pairs on average. Nine of 2,000 draws reversed at least 100. The actual deletion raised the mean score by 8.22 points, more than any draw. The revised set was unusually hard.
* [Splitting the trials](sensitivity.md) cuts the apparent stability of individual rank changes. Only 33.7% of reversal events recurred in the other half in the same direction. Difficulty matching gives mixed evidence for an effect beyond task selection.

The [earlier public audit](https://github.com/harbor-framework/terminal-bench/issues/2246) by jopoku16 already described the job coverage, handling of trials and a split of attempts to examine records. We ask which *pairwise order changes under a common deletion* recur, and how often comparable deletions produce them.

## When defective items earn credit but ranks hold

The [MMLU-Redux authors](https://arxiv.org/abs/2406.04127) documented errors and ranking effects. We applied the [2.0 annotations](https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0/tree/372ea425445d51e1ba1188c56e5e893f8138621f) to stored five-shot scores in the old Hugging Face Open LLM Leaderboard. We verified all 322,966 recorded grades for 23 systems against [the original keys](https://huggingface.co/datasets/cais/mmlu/tree/c30699e8356da336a370243923dbaf21066bb9fe) and the first maximum score. A credit means agreement with that original key. The independent annotation is a judgment that none of the listed choices is correct.

| Rows used for the comparison | Items | No correct answer | Original credits | Mean change after removal | Strict reversals |
| --- | ---: | ---: | ---: | ---: | ---: |
| Primary, unique highest score for every model | 4,040 | 18 | 273 / 414 | +0.034 points | 0 / 253 |
| Include recorded grades on tied choices | 5,656 | 36 | 436 / 828 | +0.078 points | 0 / 253 |
| Apply only these 36 deletions to the full tests | 14,042 | 36 identified | 436 / 828 | +0.029 points | 0 / 253 |

The planned filter removes half the no-answer items. The second and third comparisons are exploratory. The credit fraction falls from 65.9% to 52.7% when we retain tied scores. The full-test calculation holds every other grade fixed, including on questions outside the annotation sample. It cannot estimate how many defects those questions contain.

All 2,000 subject-matched deletions in the primary analysis also gave zero reversals. Leaving out high school microeconomics produced one reversal. The other 56 omissions gave zero. Removing all 209 explicit defects from the primary set increased mean accuracy by 1.40 points without reordering any models. Replacing 33 clear keys increased it by 0.53 points, also without a reversal. Including tied rows in the baseline produces one reversal after those same 33 replacements, with a gap below 0.5 points on at least one side.

The main result depends on the distance between scores and which systems disagree on disputed items. The [exact bound](sensitivity.md) distinguishes a pair that cannot reverse from one that stays in order only because different effects cancel. We report pair counts descriptively. Many pairs share a system, and related submissions may share a base model.
