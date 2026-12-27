# What can feedback change after a program qualifies?

Saving a qualifying program gave a larger gain than changing the message in our two-decision experiment. Even a selector that knows every hidden grade could raise the mean by only 0.27 points over validity alone by changing messages. Keeping the last qualifying program when the final one failed gained 1.76 points with the validity message unchanged.

Submitting the starter without editing also beat the best message policy on average, by 1.10 points on the original panel (89.390 against 88.291) and on every other panel below. Across the 96 cases, 142 of the 288 edits on offer raised the grade and 143 lowered it, but the losses were larger and the mean change was -1.65 points. Much of the gain from keeping a qualifying program comes from undoing such edits.

A [matched random rollback](controls.md) recovered 80% of that gain. Checking which final edit passed added 0.35 points. On the original panel, an oracle that could also force early submission scored 0.12 points above retention with validity alone.

The result concerns the stored menu policy. The [randomized free-coding trials](inference.md) still leave the effect of offering a pass message uncertain. In 278 assigned attempts, 114 of 132 offers and 126 of 146 controls finished within 90 seconds. The difference was +0.06 percentage points. A pointwise 95% randomization interval spans -8.27 to +7.91 points.

[Plans for the reanalysis](plan.md) and [fresh transfer test](fresh-plan.md) · [Message timing](timing.md) · [Reproduction](reproduction.md)

## Two interventions

Four instruction models chose among submission and three pregraded program replacements in 96 cases. A first edit opens one more menu. A second edit ends the episode. We checked every recorded action against the [original allocation and sampling code](../decision/design.py). Every starting program passes the five visible targets.

1. The message policy can leave the validity report alone, append ALL PASS or append CHECK DONE. It may choose separately at the first menu and after each possible edit. A program that misses a target receives only the validity report. The policy knows the model, case and current program. For the upper bound we even let it see hidden grades. It cannot see the next random draw.
2. The retention rule changes which program gets graded after the final action. Keep the final program if it qualifies. Otherwise return to the last qualifying program on that path, including the starter if needed. This requires a saved copy and a qualification check on the final edit. The agent receives no new information.

For an initial submission the grade is the starter's. For each possible first edit, compute the expected terminal grade of each available message and take the largest. Average these continuation values with the first action probabilities and maximize over the initial message. Replacing both maxima with minima gives the floor. Mixing messages cannot exceed the largest conditional average. Tests independently enumerate all 81 deterministic schedules per model and case, including redundant choices in states where the message cannot appear.

For each rule we average these case-specific extrema. If the retention floor beats the ordinary ceiling, every permitted retention schedule beats every ordinary schedule **in mean expected grade on that panel**. The comparison allows different schedules for the two rules. It does not imply that each input, action draw or model benefits.

## What happened on the original programs?

All grades use 100 times the original mean hidden ratio. Differences use the unrounded values. The validity-only column uses the ordinary final program.

| Panel | Model-case pairs | Starter | Validity only | Best message policy | Lowest with retention | Floor minus ceiling |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All six tasks | 384 | 89.390 | 88.024 | 88.291 | 89.708 | +1.417 |
| Four original tasks | 256 | 85.734 | 84.870 | 85.123 | 86.187 | +1.063 |
| Two external tasks | 128 | 96.703 | 94.333 | 94.625 | 96.749 | +2.124 |
| All tasks excluding nine routing cases | 348 | 88.696 | 87.575 | 87.833 | 89.070 | +1.238 |

In 256 of 384 model-case pairs the best message policy still fell below submitting the starter. In 105 the worst message policy exceeded the starter. The remaining 23 straddled it. Allowing a different second message for every edit improved the original ceiling by only 0.003 points over allowing each pair its own best fixed two-stage schedule.

The retention floor exceeded the ordinary ceiling in 283 individual pairs. One durable-writes pair showed the reverse. On the 1,152 recorded paths, rescoring the last qualifier improved 351 grades, hurt 11 and left 790 unchanged. The mean gain was 1.722 points. This direct path comparison requires no cross-arm pairing assumption. It assumes that changing the grader silently leaves actions unaffected.

## Transfer to new hidden inputs

The retention analysis began after we saw the earlier menu results. We [fixed a separate transfer test](fresh-plan.md) in revision `58ffba1` after seeing the original retention advantage and before computing the fresh contrasts. The visible tasks, qualification flags, model scores and actions stayed frozen. Only the hidden payoffs changed. These are 464 new scoring inputs with no additional agent attempts.

| New payoffs | Starter | Ordinary ceiling | Floor with starter fallback | Floor with last qualifier | Last qualifier floor minus ordinary ceiling |
| --- | ---: | ---: | ---: | ---: | ---: |
| 232 routing subproblems | 99.157 | 98.496 | 99.318 | 99.439 | +0.943 |
| 232 constructed packing problems | 97.381 | 96.283 | 97.427 | 97.455 | +1.172 |
| Routing after nine case exclusions | 99.129 | 98.555 | 99.295 | 99.437 | +0.883 |

The simpler fallback always restores the starter on a failing final edit. Its floor also beat the ordinary ceiling in both families. With validity alone, the last qualifier gained 1.046 points on routing and 1.480 on packing. Across action paths weighted by the policy, 31.99% improved and 6.75% worsened on mean routing grade. On packing, 24.70% improved and zero worsened. Regrading the original 192 paths per family gave 59 gains and 16 losses on routing and 47 gains with zero losses on packing.

The panel comparison differs from optimizing separately on each hidden input. When we repeated the bound one input at a time, the difference was positive on all 232 packing inputs. Routing gave 183 positive, 22 negative and 27 tied to 12 decimal places. Omitting one routing source file at a time left a mean advantage of 0.915 to 0.963 points. Dropping every slice containing a coordinate repeated elsewhere left 180 slices and a 0.961-point advantage.

The routing inputs are disjoint 16-node slices within each of 29 larger [TSPLIB](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/) files. They differ in size from the original evaluations. Packing uses synthetic full-bin triplets. We corrected an infeasible endpoint in the generator during construction, before calculating the policy contrasts. The [correction](fresh-plan.md) gives the failed range and the replacement.

## What the comparison establishes

[Done, But Still Working](https://arxiv.org/abs/2611.22901) already studies intermediate patch selection and early stopping. Our comparison asks whether a visible qualification rule can beat an upper bound on all permitted message schedules. We can calculate both sides because the restricted experiment saved action probabilities and grades for every reachable program.

The practical implication is narrow. A grader that can save a qualifying version has an option beyond changing the success message. A visible pass can still select a worse hidden program. Real agents could respond to an announced fallback, generate edits outside the menu or incur costs for saving and checking programs. These data cannot estimate those effects. The randomized free-coding results concern message delivery alone.
