# How much does the starting program explain?

Of 192 final programs, 187 had a higher mean score than a comparator allowed to take the best of four saved algorithms separately on each hidden input. Those 192 programs came from 32 cases, each repeated six times. Averaging the six attempts first, the final program scores beat that comparator on 29 of 32 cases. All six attempts beat it on 28 cases.

These are exploratory comparisons of saved outputs. We selected the comparisons after seeing the results. No models ran for this analysis. The four algorithms had already been scored on exactly the same inputs before the live experiment. The agent had a larger action space and a separate budget for editing. There was no random assignment between the algorithms and the agent. This comparison measures grade differences on these tasks. It cannot establish a general benefit of using a model or cost effectiveness.

## A routing data correction

The [TSPLIB archive](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/tspindex.html) contains lin318 and linhp318. Both have the same 318 coordinates in the same order. The latter requires edge 1 to 214. The original parser read the coordinates and ignored the fixed edge. Neither baseline tour satisfied it. The [published values](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/TSP-BEST.html) differ. For the ordinary closed-tour comparison we now exclude linhp318 and retain lin318. That leaves 30 blocked inputs among 48 after 2-opt, versus none before it. The former calculation counted 30 among 49.

Splitting by name put the two versions in different pools. In the live study one case contained the constrained version as a visible example, and eight others contained the ordinary version as a hidden example. No individual case included both. The agent saw no reference costs. The starter also qualifies when we substitute the ordinary reference for the visible copy. No hidden grade used the constrained reference. The overlap still invalidates a claim of globally disjoint input content.

We retain all assigned runs in the original analysis. Two additional checks omit the one affected visible case or all nine cases containing either version. Both preserve whole cases and paired assignments. These exclusions change the relative weights of routing and packing. The strict subset contains 16 packing and seven routing cases.

| Cases retained | Attempts | Beat starter | Beat best per input | Mean gain over best per input | Rapid with pass | Rapid with neutral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All 32 | 192 | 189 | 187 | 0.01618 | 43/96 | 42/96 |
| Omit one visible case | 186 | 183 | 181 | 0.01628 | 43/93 | 42/93 |
| Omit all nine | 138 | 136 | 136 | 0.01684 | 43/69 | 42/69 |

The first-action result in the separate [restricted decision study](../../decision/results.md) is more sensitive. The pass minus validity gap was +5.47 percentage points in 384 triples. Omitting the visible case gave +5.00 in 380 triples. Omitting all nine gave +3.45 in 348 triples (raw paired p = 0.195). All omissions retain the four models and all three conditions for each included case. These analyses do not replace the original tests or their multiplicity correction.

## Which routing cases matter?

Holding all other tasks fixed, we enumerated all 11,440 ways to retain seven of the 16 routing cases. Each subset keeps all four models. The pass minus validity gap in immediate submissions ranged from +2.01 to +6.61 percentage points and averaged +4.42. In 1,604 subsets the gap was at or below the +3.45 observed after excluding both versions. These subsets overlap. The count describes sensitivity to case choice and has no interpretation as a randomization p-value.

We can separate the sampled choices from the submission probabilities saved for the original menus. The average probability gap between pass and validity was +2.69 points on all cases and +2.65 after the nine exclusions. Across the 11,440 subsets it ranged from +2.58 to +3.11 points. The probability gap between pass and the equally long neutral message was smaller, +0.86 points originally and +0.80 after exclusion. The recorded probabilities varied less with case selection than the sampled choices did. These comparisons describe four models choosing among fixed options. They do not estimate how soon an agent editing code freely will finish.

## Comparators and repeated inputs

The four options are the qualifying starter and the three [program edits](../../external/checkpoints.md). Each candidate must return a valid tour or packing. The ratio is published optimum divided by cost. We compare means over ten hidden inputs. A difference of 0.01 is one point on a 100-point scale.

| Comparator | How the program is chosen | Attempts ahead | Cases ahead on average | Mean gain |
| --- | --- | ---: | ---: | ---: |
| Starter | Use the supplied program | 189/192 | 31/32 | 0.02504 |
| Visible choice | Highest mean on five visible inputs, lowest program index on ties | 187/192 | 30/32 | 0.01776 |
| Best fixed | Highest mean on all ten hidden inputs | 187/192 | 29/32 | 0.01666 |
| Best per input | Highest score on each hidden input separately | 187/192 | 29/32 | 0.01618 |

The last two comparisons use hindsight. A higher mean can coexist with losses on individual inputs. In 176 attempts the final grade exceeded the best-per-input comparator by at least 0.01. No new edits or grading calls contributed to these results.

The 1,920 hidden evaluations used only 51 distinct serialized inputs. We grouped identical input files by content, averaged their score differences over every appearance, then averaged those differences with equal weight per input within a family. An input can appear in several cases with different starters. Positive counts refer to the average over appearances. Distinct inputs are not independent trials.

| Family | Unique inputs | Above starter | Above best per input | Mean gain over best per input |
| --- | ---: | ---: | ---: | ---: |
| Packing | 32 | 32 | 32 | 0.02045 |
| Routing | 19 | 19 | 17 | 0.01217 |
| Routing after all nine omissions | 18 | 18 | 15 | 0.00842 |

## Timing

All 11 pairs that disagreed at 90 seconds came from packing. The pass arm took 3.94 seconds longer on average for packing and 1.42 seconds less for routing. Across all observed cutoffs, the largest absolute difference between cumulative completion fractions was 10.42 points within each family and 5.21 points pooled. The maxima can occur at different times. These descriptive differences do not establish an effect or equivalence.

## Reproduction

Run from the repository root with Python 3.12 or later.

```sh
python3 -B live/robustness/report.py | cmp - live/robustness/results.json
```

The public [aggregates](aggregates.json) give each case's visible selection and mean of the best available scores per input. The anonymous input rows give appearance count in cases, mean difference versus the starter and mean difference versus best per input. Weighting by appearances must recover the full mean in each family. The report verifies this identity and checks the original allocation commitment. It uses the released actions and measures, without loading a model.

Rebuilding aggregates with derive.py requires the original private grade records and solver bank. It checks input identity, program IDs, starting costs, hidden score means and the exact overlap pattern before writing results. The independent [source audit](../../external/unconstrained.py) reads the pinned public routing archive and reference table. It checks the extra section and verifies the corrected starter inequality. No source files, session logs or individual hidden solutions are included here.
