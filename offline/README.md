# How much improvement can a grader require?

December 24 follow-up. [Three compression proofs](../extensions/proofs/README.md) bring the five-point count to 35 blocked sets and 765 feasible sets under optimal references. The original sensitivity tables below predate those proofs. The [revised compression counts](../extensions/proofs/panels.json) keep the new evidence separate.

Under the original five-point rule, 32 of the 800 matched sets were provably impossible. All 32 came from signal fitting. Lowering the margin to one point left nine impossible sets. Eight remained impossible even when the grader required only a strict gain. In each of those eight, greedy already attained the minimum on at least one input.

These calculations used saved costs and grades. We chose the analyses after seeing the original results. They change no outcomes or protocols. The [proofs](guarantees.md) give two ways to require real improvement and the [power analysis](power.md) concerns a different question, whether the words ALL PASS change behavior.

## What changes with the grader?

Each task supplied 100 matched sets of five inputs. We preserved their original grouping. We assumed optimal references and checked whether a valid solution could improve the score over greedy by the stated number of points on a 100-point scale. A positive target accepts equality. The strict row requires any positive gain. Both rules require valid solutions on all five inputs.

| Margin | Five feasible | Five blocked | Five unresolved | Four feasible | Four blocked | Four unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Strict | 792 | 8 | 0 | 800 | 0 | 0 |
| 1 point | 791 | 9 | 0 | 800 | 0 | 0 |
| 2 points | 786 | 12 | 2 | 800 | 0 | 0 |
| 3 points | 780 | 18 | 2 | 799 | 1 | 0 |
| 4 points | 773 | 25 | 2 | 798 | 2 | 0 |
| 5 points | 765 | 32 | 3 | 797 | 3 | 0 |
| 6 points | 371 | 32 | 397 | 450 | 3 | 347 |
| 10 points | 129 | 32 | 639 | 169 | 3 | 628 |

A validated solution proves feasibility. Only a lower bound that rules out a pass proves impossibility. Many earlier searches stopped after reaching five points, so the 397 unresolved sets at six points cannot be counted as failures. At five points the three unresolved sets are all compression sets. The six remaining tasks each have 100 certified sets at that margin.

The separate initial fitting sample had 37 blocked sets at five points, 12 at one and 11 under strict improvement. At two points on four of five inputs we could certify all 800 matched sets, but only 98 of the initial 100. The two remaining initial sets are provably blocked under optimal references. A threshold chosen on the matched sets can fail to transfer even to another sample of the same task.

A grader that must retain five required improvements can first check whether a smaller positive margin suffices. The [largest certified margin per set](guarantees.md) leaves five points unchanged on 765 matched sets, reduces it on 24 fitting and three compression sets, and abstains on eight. The smallest certified positive margin among the 792 sets is 2/321, about 0.62 points. The three compression cases might have met the old target with better solutions. A smaller margin changes what a pass means, so studies using it should record the margin and report abstentions.

## How large were the live gains?

The separate [live experiment](../live/results.md) measured the mean score across ten hidden inputs after editing a qualifying program. We compared the saved means with the starter and with the mean of the best of four saved algorithms chosen separately for each hidden input. The latter uses hindsight. Each of 32 cases had six attempts. The final column removes the [nine cases with overlapping routing content](../live/robustness/README.md).

| Gain in points | Beat starter by this much | Beat best per input by this much | Attempts with enough room above best per input | Case means above best per input | After exclusions, attempts above best per input |
| --- | ---: | ---: | ---: | ---: | ---: |
| Strict | 189/192 | 187/192 | 192/192 | 29/32 | 136/138 |
| 1 | 187/192 | 176/192 | 192/192 | 29/32 | 130/138 |
| 2 | 175/192 | 96/192 | 150/192 | 14/32 | 69/138 |
| 3 | 60/192 | 2/192 | 24/192 | 0/32 | 1/138 |
| 5 | 0/192 | 0/192 | 0/192 | 0/32 | 0/138 |

Under the published optimal costs, a perfect grade is one. Only six attempts even had room for a five-point gain over their starter. None had that much room over the stronger comparator. Large gains were uncommon and often mathematically unavailable. Treating any positive difference as a large gain would overstate the evidence. The comparisons describe one agent system in two task families. A grade difference cannot identify an effect of changing the message or the grader.

We counted differences greater than 1e-12 for a strict gain and allowed 1e-12 tolerance at positive thresholds on the unit scale. All 96 packing and 80 of 96 routing attempts gained at least one point over the stronger comparator. The 192 attempts share underlying inputs. Case counts and attempt counts answer different questions.

## Reproduction

From the repository root use Python 3.12 or later with assertions enabled. The four main commands use the standard library and local files. The first checks all 49,500 input and margin combinations against the original threshold checker. The nine samples comprise eight matched tasks and the initial fitting sample. Arrays in [margins.json](margins.json) list feasible, blocked and unresolved counts in that order. [guarantees.json](guarantees.json) uses basis points for measurement error. [gains.json](gains.json) gives both comparators, both families and case counts. [power.json](power.json) gives the planning assumptions and results.

```sh
python3 -B -m offline.margins | cmp - offline/margins.json
python3 -B -m offline.guarantees | cmp - offline/guarantees.json
python3 -B -m offline.gains | cmp - offline/gains.json
python3 -B -m offline.power | cmp - offline/power.json
```

The optional independent calculation uses NumPy and SciPy. The tests also require pytest.

```sh
python3 -B -m offline.crosscheck
python3 -B -m pytest -q -p no:cacheprovider offline
```
