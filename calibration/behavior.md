# What the existing trials leave uncertain

These are exploratory analyses of saved outcomes. The three designs have different eligibility rules, messages and interventions. We did not pool them. No new model ran. The human coding study is separate.

## Finite-sample interval for rapid completion

In [the public-instance experiment](../live/README.md), 96 pairs each received one message of each kind, assigned by an independent fair bit. The difference in rapid completion within 90 seconds was +1.04 percentage points for ALL PASS versus CHECK DONE. Six pairs favored ALL PASS, five favored CHECK DONE and 85 tied. Inverting randomization tests gives a conservative 95% interval of **−10.94 to +13.02 percentage points** for the mean treatment effect on the 192 scheduled slots. This interval allows both a meaningful slowdown and a meaningful speedup.

Each of 32 cases has three pairs. Four cases favored ALL PASS on average, three favored CHECK DONE and 25 tied. Omitting one case at a time gives differences from −1.08 to +3.23 points. Removing the nine cases affected by the earlier routing overlap leaves 69 pairs, a difference of +1.45 points and a separate interval of −13.04 to +15.94 points. Inputs can still repeat within splits. These are separate sensitivity checks without simultaneous coverage.

For each pair the observed treated-minus-control difference is x in {−1,0,1}. The unobserved difference if the labels had been reversed is y in the same set. The mean causal effect across 2n slots is the sum of x + y divided by 2n. Conditional on all potential outcomes, the observed contrast minus this mean, multiplied by 2n, has the distribution of a sum of independent fair signs times |x − y|. Only the counts a of weights one and b of weights two matter. This argument requires the original assignment scheme, well-defined potential outcomes and no interference between slots. It does not require independent task difficulties or a constant treatment effect.

[The calculation](behavior.py) tracks every reachable triple (a, b, sum of x − y) by dynamic programming. For each triple we compare the absolute deviation to the exact two-sided tail for a unit-weight and b double-weight signs, retaining schedules with probability greater than 0.05. The true schedule is among the candidates. Projecting all accepted schedules onto their effect and taking the enclosing interval gives at least 95% coverage under the design. The result refers to these slots only. Unmeasured interference through shared quotas or timing would threaten this interpretation.

## Missing qualification snapshots

The [free coding experiment](../grid/confirm/results.md) assigned 175 attempts. All have a recorded primary endpoint. Twenty-four lack a copy of the qualifying program, eight of 83 offers and 16 of 92 controls. Among observed pairs, seven improved and 11 changed the main file. Counting each missing binary outcome both ways gives the following bounds.

| Arm | Attempts | Improved | Main file changed |
| --- | ---: | ---: | ---: |
| Pass | 83 | 4 to 12 | 6 to 14 |
| Validity alone | 92 | 3 to 19 | 5 to 21 |
| All | 175 | 7 to 31 | 11 to 35 |

The between-arm difference in improvement rates ranges from −15.83 to +11.20 points before sampling uncertainty. Improvement uses the recorded raw mean score. In a separate sensitivity calculation we clip each mean grade to [0,1] because the raw ratios can exceed one. Setting missing clipped starting grades to one or zero bounds the average change at −0.91 to +12.81 points. These are missing-data bounds, not confidence intervals. Replay noise and edits to other files remain possible. No causal effect of deciding to edit follows.

The task-weighted difference in rapid completion among the 175 eligible slots was −3.06 points. If the only policy change is the message delivered at qualification, so nothing changes before qualification and ineligible slots have zero effect, the corresponding difference over all 224 scheduled slots is −2.39 points. This rescaling does not estimate a policy that changes when an agent qualifies.

[All intervals, exact accepted numerators and diagnostics](behavior.json) · [Small-sample checks](test_study.py)
