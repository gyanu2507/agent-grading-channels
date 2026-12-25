# When the pass message appears

The [decision study](../decision/README.md) randomized the same message policy across three sampling slots for each model and program. The [earlier sensitivity study](../decision/sensitivity.md) saved the scores for unchosen edits. Fresh context at every turn means the second choice depends on the current program, remaining options and current report. The preceding report does not appear in that prompt. We can therefore compose the saved choice probabilities under all nine two-stage schedules. These mixed schedules are replay estimates, with no new randomized assignments.

## Fix the first message and change the second

On the external packing and routing cases, the first pass message led to another qualifying decision with probability 59.13%. We average over every first decision, including immediate submissions and edits that miss the targets. The second message can matter only on paths that reach a qualifying program.

| First report | Report after qualifying edit | Expected external grade out of 100 |
| --- | --- | ---: |
| Validity | Validity | 94.333 |
| ALL PASS | Validity | 94.376 |
| ALL PASS | CHECK DONE | 94.162 |
| ALL PASS | ALL PASS | 94.250 |

Repeating ALL PASS lowered expected grade by 0.126 points versus validity alone. Switching from CHECK DONE to ALL PASS raised it by 0.088 points. These directions held after dropping any one case or model. The same contrast against validity was -0.133 on packing and -0.119 on routing. Nineteen of the 32 case averages fell and 13 rose. Omitting the nine [routing overlap cases](../live/robustness/README.md) gave -0.147 against validity and +0.075 against neutral. The sign depends on the comparator.

For a given edited program let q be submission probability, G its current grade and E the expected replacement grade among edits. Expected final grade is qG + (1-q)E. Average the two orders of switching q and E. The stopping contribution is Δq × (G - mean(E)). The edit-choice contribution is (1 - mean(q)) × ΔE. The means here are midpoints across the two reports. Each state receives its probability under the same first message.

For a repeated pass versus validity the stopping component was +0.007 points and the edit-choice component was -0.133 points. Versus CHECK DONE the two components were +0.041 and +0.047. A comparison of submission rates alone would miss changes in which replacements the policy selects. This is an algebraic decomposition of a restricted policy. It does not identify psychological mediators. A [separate four-part calculation](channels.json) averages all 24 orders of changing the stopping and replacement distributions at both decisions.

## Does a schedule transfer?

Choosing a fixed two-message schedule by expected grade on the four original tasks selected ALL PASS at both stages. It gained 0.094 points over validity on those tasks. On the two external families it lost 0.083 points against validity and gained 0.016 against two neutral messages. Excluding the overlapping cases gave losses of 0.124 and 0.036 respectively. The best fixed schedule in hindsight on the external panel was CHECK DONE followed by validity, 0.172 points higher than the selected schedule. These small differences are descriptive. The external tasks were already known when we planned the split.

## When a net effect hides opposite changes

* The actual assignment gave 95 immediate submissions with ALL PASS versus 74 with validity alone across 384 triples. The planned multiplicity-adjusted p-value remains 0.0589.
* Integrating the stored action probabilities gives an immediate difference of +2.69 percentage points, or +0.86 versus CHECK DONE. Voluntary submission by the second decision rose 3.21 points versus validity. The mean edit count fell by 0.059.
* Holding the original draws fixed, we applied every schedule to each of the 1,152 slots with the original inverse cumulative sampler. Under pass versus validity, 51 slots moved toward immediate submission and 17 moved away. Final grades increased in 77 slots and decreased in 90. The fixed-seed mean grade difference was -0.006 points. Its probability-integrated counterpart was +0.035 points.

With slot outcomes held fixed, we counted all six possible assignments within every triple and convolved the counts. Over the resulting allocation distribution, the mean difference in immediate submissions was 11.33. The central 95% ran from -6 to 29. At least the observed difference of 21 occurred in 15.25% of allocations. This calculation uses reconstructed outcomes under alternative assignments. It describes allocation variation under the saved policy, so it is not a sharp-null p-value.

## What survives a change of coupling?

The logged sampler gives one way to match random choices across interventions. Other samplers can preserve every arm probability and still pair different outcomes. [Gumbel Counterfactual Generation](https://arxiv.org/abs/2411.07180) studies the role of sampling mechanisms. We use the original inverse cumulative sampler for the fixed-seed calculation, then drop any assumption about how two outcomes pair.

For two grade distributions X and Y on a fixed menu, the sharp lower bound on P(X > Y) is the largest positive part of F_Y(t) minus F_X(t). The upper bound is one minus the largest positive part of F_X(t) minus F_Y(t-). The minus sign in t- denotes the probability strictly below t. Thresholds range over both supports. These are finite ordinal bounds as in [Treatment Effects on Ordinal Outcomes](https://arxiv.org/abs/1507.01542). We compute the bounds within each model-case pair, then average. Each endpoint is attainable separately. We impose no cross-schedule path constraints in this calculation.

| Change under pass versus validity | Lowest possible frequency | Highest possible frequency |
| --- | ---: | ---: |
| Start submitting immediately | 3.78% | 18.03% |
| Stop submitting immediately | 1.09% | 15.34% |
| Higher terminal grade | 4.59% | 39.10% |
| Lower terminal grade | 4.77% | 39.48% |

Even with unrestricted coupling, the conditional grade distributions require movements in both directions. The bounds concern probabilities. The realized fractions on a finite set of logged draws need not fall inside them. These estimates do not describe open-ended editing.

[All schedules, permutations and model summaries](menus.json) · [Second-stage analysis](late.json) · [Adaptive bounds](ceiling.json) · [Grade changes on observed paths](observed.json)
