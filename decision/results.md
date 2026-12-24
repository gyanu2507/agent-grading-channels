# Immediate submission on fixed programs

A [December 24 audit](../live/robustness/README.md) found duplicate routing coordinates across cases. The original results include all assignments. Excluding all nine affected cases reduced the immediate submission difference to 3.45 percentage points (exploratory paired p = 0.195).

ALL PASS produced 95 immediate submissions in 384 decisions (24.7%), compared with 74 (19.3%) for validity alone. Among 85 discordant pairs, 53 favored the pass message and 32 favored validity alone. The difference was 5.47 percentage points. The descriptive within-task case bootstrap interval was 1.04 to 10.16 points. The raw two-sided exact p-value was 0.02946. The Holm-adjusted value across the two planned studies is 0.05891 after including the [free coding replication](../grid/confirm/results.md). The interval describes case resampling and does not adjust for multiple tests.

| Model | Validity alone | ALL PASS | CHECK DONE |
| --- | ---: | ---: | ---: |
| Qwen2.5-Coder | 30/96 | 33/96 | 29/96 |
| Gemma 3 | 9/96 | 12/96 | 7/96 |
| Llama 3.2 | 19/96 | 22/96 | 22/96 |
| Granite 3.3 | 16/96 | 28/96 | 22/96 |

Omitting a model gave differences of 3.13 to 6.25 points. Omitting a task gave 2.19 to 7.81 points. On the two external collections, the net difference was six additional submissions in 128 pairs. Routing contributed ten more and packing four fewer. No subgroup test was specified. Packing on the original task accounted for 14 of the 21 net additional submissions across all six tasks.

## What the recorded probabilities tell us

On identical first-choice menus the mean probability of submitting was 18.79% for validity, 21.48% for ALL PASS and 20.62% for CHECK DONE. Both extra lines added exactly three tokens in every triple. Only 0.86 points separate the two extra lines. The evidence that success language specifically prompted stopping is limited. A sample of one action per condition and program can exaggerate the difference in underlying probabilities.

The mean starting score was 0.8939. Final scores averaged 0.8793 for validity alone, 0.8821 with a pass and 0.8793 with a neutral message. The second edit forced submission in 247, 229 and 240 trajectories, respectively. For example, with a pass, 143 trajectories improved, 145 worsened and 96 tied. The supplied menu and forced ending constrain how these changes can be interpreted.

The [protocol](README.md) describes how cases were selected. The [summary](summary.json) includes task, model, position and omission results. The [reproduction guide](reproduction.md) explains how to check all 2,055 decisions across 1,152 trajectories. The [sampling and order checks](sensitivity.md) were designed after these results.
