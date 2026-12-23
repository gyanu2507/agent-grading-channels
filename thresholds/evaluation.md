# Validation and sensitivity to calibration

Signal fitting had 37 blocked sets out of 100 in the initial sample and 32 out of 100 in the matched sample under optimal references. **If the reference need only be no worse than greedy, 37 and at least 29 sets remain blocked.** Both original impossible inputs also remain blocked. This conclusion needs proofs of minimum cost or sufficient lower bounds. It does not require that a grader use the minimum as its reference.

The [validation plan](plan.md) followed the original study. We already knew the five-point outcomes and the main replay results. The [reference sensitivity study](reference-study.md) and cheap-bound check are exploratory additions. None of these calculations adds agent trials or changes any assigned outcome.

## How much reference quality matters

At a five-point margin with positive optimum M, baseline cost G and feasible reference cost R no greater than G, a validated cost at most 19G/20 certifies a pass. A proved lower bound greater than 20G/21 rules it out. The narrow interval in between depends on which reference the grader uses. Both sides of this [test](theory.md) are sharp.

| Fitting sample | Inputs blocked with optimal R | Inputs blocked for every R at least as good as greedy | Sets blocked with optimal R | Range of blocked sets for M ≤ R ≤ G |
| --- | ---: | ---: | ---: | ---: |
| Original visible | 2/5 | 2/5 | 1/1 | 1/1 |
| Initial | 40/500 | 40/500 | 37/100 | 37/100 |
| Matched | 35/500 | 32/500 | 32/100 | 29 to 32 of 100 |

The lower endpoint is attained by choosing R = G and the upper by choosing R = M. On matched seed 7,400,041, the minimum is 307 and greedy costs 323. A reference cost of 307 makes a pass impossible. A valid reference of 311 admits a pass by the same optimal solution. The other two inputs whose classification can vary are seeds 7,400,318 and 7,400,401.

The separate [external sensitivity data](../external/sensitivity.csv) use independent routing and packing instances with the same experimental rule. For example, 29 of 30 routing targets that fail under optimal references with the improved tour baseline still fail for every reference no worse than that baseline. This tests our rule on their inputs. It does not identify a native fault in those libraries.

### Rechecking the paired comparison

On the last 90 matched sets, 26 fitting sets are certainly blocked and two more may be blocked. We took both as feasible and all three unresolved compression sets as blocked. None of the 540 sets across the other six generators can be blocked given the validated witnesses, even with an arbitrary feasible reference. We repeated the [planned calculation](../paper/panels/extension.md) under this different assumption. It is a sensitivity analysis.

| Comparison with fitting | Fitting only blocked | Other only blocked | One-sided p after multiplying by seven | Simultaneous lower bound on excess rate |
| --- | ---: | ---: | ---: | ---: |
| Compression | 25 | 2 | 0.00001977 | 6.36 percentage points |
| Each of six others | 26 | 0 | 0.0000001043 | 12.25 percentage points |

All 32 binary assignments to the five uncertain sets gave adjusted probabilities no larger than the one reported for compression. The one-sided exact tests condition on discordances. The rate bounds invert binomial tails at 0.05/8, with a lower bound for fitting and upper bounds for each comparator. The simultaneous 95% interpretation uses the same assumption of independent paired draws across positions as the original analysis. It covers the eight rates for this design, without a correction for choosing this sensitivity analysis after seeing the original results.

### A different guarantee on the reference

Suppose instead that each valid reference costs at most (1 + ε)M. This allows references worse than greedy. For each of the 77 blocked fitting inputs, we found the least attainable reference cost for which the optimum passes. A set remains blocked for every such calibration if any constituent needs a cost above the guarantee. We allow reference choices separately on each input. These are sharp ranges of possible counts under that freedom, not probabilities for a particular reference generator.

| Maximum excess cost | Blocked original sets | Blocked initial sets of 100 | Blocked matched sets of 100 |
| --- | ---: | ---: | ---: |
| 1% | 1/1 | 37 | 32 |
| 2% | 1/1 | 37 | 29 to 32 |
| 5% | 1/1 | 36 to 37 | 29 to 32 |
| 10% | 0 to 1 of 1 | 0 to 37 | 0 to 32 |

For each minimum M, we found the first integer reference cost R ≥ M meeting the original inequality. We advanced that boundary, if needed, to the parity of M. The sum of the predicted signal over all 16 positions is invariant to cyclic shifts. Each position has three observations. Since the absolute value of an integer has its parity, all attainable absolute errors on the same input also have the same parity.

We enumerated the eight phases in two groupings, stopping only when a solution attained this boundary or all 16^8 choices had been examined. The two groupings agreed. We validated both witnesses for each input with the original task code. In 20 of 77 cases the first parity-compatible cost was unattainable and the search found the next attainable cost above it. For example, input 3 needs at least 324 after the parity check, but 326 is the least attainable reference that works. The thresholds using the controller's floating-point arithmetic produced the same least attainable costs on these 77 cases. See the [released costs](reference-costs.csv). This experiment leaves the original references untouched.

## How much evidence the checker needs

We generated 300 five-input panels, each with three available positive integer costs per input and independently selected greedy and reference solutions. For each panel we tried six rules. We enumerated every available score to label the 1,800 panel-rule combinations. There were 1,077 feasible combinations and 723 blocked ones. The six results on one panel are dependent. These are software controls.

| Evidence supplied | Correct feasible decisions | Correct blocked decisions | Unresolved | Wrong decisions | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline and reference only | 706 | 0 | 1,094 | 0 | 39.2% |
| Also the best solution as a witness | 1,077 | 0 | 723 | 0 | 59.8% |
| Also proof of the minimum | 1,077 | 723 | 0 | 0 | 100% |

Supplying the true minimum as a lower bound makes the last row an arithmetic check. It gives no estimate of how often a solver can prove an optimum. With only the first two levels of evidence every blocked panel remained unresolved. Requiring a feasible decision before running agents would also withhold 371 sound combinations in the first row.

As a separate diagnostic we checked two cheap lower bounds on 1,000 fitting inputs. At each position with observations $a_i\le b_i\le c_i$, the minimum absolute error without a shared signal model is $c_i-a_i$. The total prediction across positions must also equal S, the sum of the wave entries. Write A, B and C for the sums of the respective order statistics. Starting at all medians, each unit of movement costs one until the outer observations and three thereafter. The fixed-sum relaxation therefore adds $|S-B|+2\max(0,A-S,S-C)$ to $C-A$. This tightened 991 of 1,000 bounds, but neither relaxation proved any of the 75 impossible inputs. Exact search mattered in this study.

## Other rules and measurement error

We replayed the eight original panels using their actual references. Only fitting was blocked under the original rule. We then evaluated 900 previously published synthetic sets, 100 initial fitting sets and 100 per generator in the matched sample. Each entry below is a count of blocked sets, with unresolved counts noted separately. References are assumed optimal in this table.

| Rule | Initial fitting | Matched fitting | Other seven generators |
| --- | ---: | ---: | ---: |
| Five points, five required | 37 | 32 | 0 blocked, 3 unresolved |
| Five percent relative score gain | 37 | 29 | 0 blocked, 3 unresolved |
| Five points with target capped at one | 0 | 0 | 0 |
| Five points, four of five required | 2 | 3 | 0 |

With exact cost reporting, the original rule gives 828 feasible, 69 blocked and 3 unresolved sets. In a hypothetical stress test with candidate costs reported anywhere within 1% of their true values, we could certify 389 feasible and 53 blocked, leaving 458 unresolved. The existing search often stopped as soon as a witness crossed the exact threshold. Losing this certificate does not establish a change in feasibility. The actual tasks use exact integer costs.

## Sensitivity to grouping

The input rates under optimal references were 8% and 7%. For random regrouping, we draw five different labels uniformly from the corresponding 500. Independent draws use the observed input rate as a plug-in marginal. Arbitrary dependence uses only that marginal at each position. These design scenarios are separate from sampling uncertainty.

| Sample and required passes | Observed | Uniform regrouping | Independent draws | Arbitrary dependence |
| --- | ---: | ---: | ---: | ---: |
| Initial, five | 37% | 34.21% | 34.09% | 8% to 40% |
| Matched, five | 32% | 30.54% | 30.43% | 7% to 35% |
| Initial, four | 2% | 5.35% | 5.44% | 0% to 20% |
| Matched, four | 3% | 4.17% | 4.25% | 0% to 17.5% |

## Reproduce

Run from the repository root with Python 3.12. The standard-library checks include small finite calibration worlds, arbitrary dependence, integer boundaries, shared objectives, the 32 uncertain assignments and exact report reconstruction.

```sh
python3 -B -m unittest thresholds.test_thresholds
python3 -B -m thresholds.validate | cmp - thresholds/results.json
```

To regenerate the [alternate costs](reference-costs.csv), use a C++17 compiler and a directory for temporary binaries. The search uses a vectorized implementation on ARM NEON systems and scalar arithmetic elsewhere. The second build checks reduced domains against Python enumeration. Add `--repository` to the full command in the grid environment to compare generated instances with the original task and validate every new witness. Rerunning the original optimum searches is a [separate check](../paper/feasibility/README.md).

```sh
d=$(mktemp -d)
c++ -std=c++17 -O3 thresholds/next_cost.cpp -o "$d/next"
c++ -std=c++17 -O3 -DSCALAR thresholds/next_cost.cpp -o "$d/scalar"
python3 -B thresholds/alternate.py "$d/scalar" --small-only
python3 -B thresholds/alternate.py "$d/next" --workers 2 > "$d/costs.csv"
cmp "$d/costs.csv" thresholds/reference-costs.csv
```
