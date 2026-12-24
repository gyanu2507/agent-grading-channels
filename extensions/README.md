# What an attainable target buys

A pass can be guaranteed mathematically and still be difficult to earn. On 40 new facility-location problems, our five-point rule excluded even an optimal solution every time. A margin based on a validated solution certified 38 opportunities for strict improvement. Of those 38 margins, 32 were smaller than one point. The calibration solution itself cleared only four. Five rounds of local improvement cleared 36.

We fixed the [design](plan.md) before computing the fresh costs. This follow-up builds on earlier exploratory work. We made no new agent calls. The other analyses below use historical outcomes. None estimates the effect of showing a new target to an agent.

## Fresh validation and rule comparison

We used all 40 [OR-Library p-median problems](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/pmedinfo.html) and generated 500 assignments and 500 weighted vertex covers. We checked the published p-median optima against the costs of all our feasible solutions and used the published values as given. Floyd-Warshall and Dijkstra agreed on all 40 distance matrices using the last listed weight for repeated edges. For assignment, subset search and a linear assignment solver agreed on every optimum. For vertex cover, recursive branching and exhaustive enumeration agreed on every optimum.

For minimum cost M, greedy cost G and a validated solution of cost W, set the reference to M. The score for cost C is M/C and b = M/G. The [adaptive rule](../offline/guarantees.md) requires a gain of min(0.05, 1 − W/G) when W < G. Otherwise it abstains. Abstention means we cannot certify a strict gain with that solution. A known optimum would let a designer determine the exact amount of room. The adaptive threshold is chosen without using the optimum, though scoring still uses the reference.

| Family | Inputs | Five-point target impossible | Adaptive target offered | Abstained despite possible gain | Adaptive gain below one point | Calibration solution passed | Challenger passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Facility location | 40 | 40 | 38 | 0 | 32 | 4 | 36 |
| Assignment | 500 | 12 | 468 | 27 | 3 | 399 | 191 |
| Vertex cover | 500 | 123 | 377 | 54 | 7 | 332 | 18 |
| Total | 1,040 | 175 | 883 | 81 | 42 | 735 | 245 |

Of 157 abstentions, 76 occurred at a greedy optimum and 81 missed a genuine opportunity. The optimum passed every offered adaptive target and greedy passed none, as the proof predicts. A calibration solution can still fail because the score gain is M/W − M/G, which can be below 1 − W/G when M < W. The guarantee concerns existence. The initial plan's suggestion that success of W is automatic was incorrect.

The calibration and challenger procedures differ by task. For facility location, the challenger continues the same best-swap search, so its gains cannot establish transfer to an unrelated algorithm. Assignment uses a row reversal instead of a pair exchange. Vertex cover uses deletion from greedy instead of choosing by cost per uncovered edge. None of these fixed challengers has an equalized search budget.

| Rule | Optimum passes | Impossible | Abstentions | Greedy passes | Challenger passes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Five points | 865 | 175 | 0 | 0 | 211 |
| One point | 940 | 100 | 0 | 0 | 265 |
| Relative gain of 5% | 870 | 170 | 0 | 0 | 228 |
| Five points capped at one | 1,040 | 0 | 0 | 76 | 296 |
| Any strict gain | 964 | 76 | 0 | 0 | 300 |
| Half the gap between b and one | 1,040 | 0 | 0 | 76 | 187 |
| Adaptive | 883 | 0 | 157 | 0 | 245 |
| Adaptive with a one-point minimum | 841 | 0 | 199 | 0 | 214 |

Counts keep every input. The last rule abstains when the certified margin falls below one point. Relative means a score at least 1.05b. Half-gap and capped targets both permit greedy at an optimum. The five-point rule and the adaptive rule each have drawbacks. In assignments, for example, the adaptive rule certifies fewer targets than the number attainable under five points. In consecutive five-input sets, only 71 of 100 assignment sets had five adaptive offers versus 88 sets with attainable fixed targets. Vertex cover gave 25 versus 28 and facility location gave six of eight versus zero. We used individual margins for these sets, requiring all five to pass. The order of the 40 public files is fixed. These counts do not estimate prevalence on an arbitrary benchmark.

The [paired comparison](grouping.md) found 65 inputs covered only by the adaptive rule and 47 covered only by the fixed rule. Requiring all five reversed the difference. The adaptive rule covered 102 of 208 sets and the fixed rule covered 116. The same direction held in expectation under random grouping within each family. All 36 added challenger passes came from facility location.

[Every cost](fresh.csv) · [All eight rule comparisons](rules.json) · [Independent verification of saved decisions](test_followup.py)

## The last three compression inputs

[Integer lower bounds](proofs/README.md) rule out all three remaining compression targets in the earlier 800-set study under optimal references. This leaves 32 blocked sets in signal fitting, three in compression and none in the other six families. The planned analysis had already counted the open cases as blocked. Its adjusted probability is unchanged. The new proof applies to these generated inputs and the assumed reference. It does not establish a prevalence rate on unrelated benchmarks.

## Does changing the scoring rule change system order?

We kept all 640 common grid attempts, including timeouts. Each system has eight tasks, eight conditions and five attempts per cell. Sol had the higher pooled mean hidden ratio (0.9520 versus 0.7129) and higher shares at all five cutoffs. The same ordering held after each single-task omission. The two systems used different harnesses and had different timeout rates. These results describe the system configurations.

| Cutoff | Grid reversals in 64 cells | Grid ties | Restricted menu reversals in 108 pair comparisons | Menu ties |
| --- | ---: | ---: | ---: | ---: |
| 0.80 | 1 | 12 | 4 | 77 |
| 0.90 | 1 | 9 | 4 | 59 |
| 0.95 | 2 | 13 | 2 | 73 |
| 0.99 | 1 | 45 | 0 | 108 |
| 1.00 | 4 | 51 | 0 | 108 |

A reversal means the order by average final ratio strictly reverses when comparing the fraction at or above a cutoff. A tie in either comparison cannot reverse. No mean ratios tied within a cell. For the menu, each of 18 task and message cells contributes six pairs of systems. The same cases appear under different messages. The five cutoffs overlap. These comparisons are descriptive.

Across all 288 decisions per menu system, Granite had a slightly higher mean than Llama (0.8813 versus 0.8805), but Llama led at 0.90 (36.46% versus 33.68%) and 0.95 (20.49% versus 19.44%). No system reached 0.99 in that experiment. After [excluding nine overlapping cases](../live/robustness/README.md), the pooled ranking had three reversals at 0.90 instead of one. The restricted menus constrain attainable grades.

[Ranking results](rank.json) list the mean first, then the shares in table order. Change triples give reversals, cutoff ties and mean ties. The pooled results weight attempts equally. Equal cell weights and omission of each task are reported separately.

## External benchmark records

We reanalyzed [EvalPlus](https://evalplus.github.io/leaderboard.html) scores and [SWE-bench archived submissions](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation). These comparisons ask how often an ordering changes when tests or weighting change. Neither benchmark uses our five-point rule. We read published results without executing submissions. The counts concern archived entries, which can include related systems and configurations.

| Comparison | Entries | Pairs untied under both | Reversals | Share of untied pairs |
| --- | ---: | ---: | ---: | ---: |
| HumanEval versus HumanEval+ | 125 | 7,656 | 114 | 1.49% |
| MBPP versus MBPP+ | 89 | 3,883 | 125 | 3.22% |
| SWE-bench Verified, issue versus repository weighting | 135 | 9,008 | 492 | 5.46% |
| SWE-bench Lite, issue versus repository weighting | 84 | 3,468 | 224 | 6.46% |

On the [pinned EvalPlus leaderboard](https://github.com/evalplus/evalplus.github.io/blob/87418456d3a8c2bc6265f24ff91d2dd0e7993f4b/results.json), 122 HumanEval scores fell and three were unchanged. All 89 paired MBPP scores fell. The other 36 entries lacked a paired score and were omitted only for MBPP. Mean drops were 4.97 and 11.29 percentage points. Requiring both differences to exceed 0.1 point in magnitude retains 114 and 124 reversals respectively. EvalPlus uses its own MBPP subset. We did not independently run the tests.

For SWE-bench we counted distinct resolved IDs over 500 or 300 tasks. We compared that fraction with the mean of the 12 repository-specific fractions. We reconstructed each roster by taking the union of generated and missing-generation IDs in reports containing both. Seven Verified and 18 Lite reports independently contained the complete respective roster. All resolved IDs were unique within a report and belonged to that roster. We retained all reports, including those with missing logs, and kept the full denominator. The largest repository contributed 231/500 and 114/300 issues. Removing it instead of reweighting yielded 260 and 126 reversals versus the original order. These are sensitivity checks. Equal weighting changes the question the score answers. The archived results do not establish a grader defect.

We checked [the size of each reversal](reversals.json) after seeing the counts. We kept pairs only when the gap reached the indicated number of percentage points under both scoring methods. For Verified, 121 pairs reversed by at least two points each way. Twelve reversed by at least five. Neither original co-leader remained first when repositories received equal weight. The leader also changed on Lite. The leaders on both EvalPlus comparisons stayed the same, including the tie on HumanEval.

| Comparison | At least one point | At least two | At least five | Reversal share after removing one entry |
| --- | ---: | ---: | ---: | ---: |
| HumanEval | 52 | 8 | 0 | 1.39% to 1.51% |
| MBPP | 45 | 14 | 0 | 2.90% to 3.29% |
| Verified | 256 | 121 | 12 | 5.22% to 5.54% |
| Lite | 127 | 48 | 1 | 6.03% to 6.62% |

The final column removes each entry in turn and recomputes the fraction among all remaining untied pairs, with no minimum difference. These ranges measure dependence on individual entries. Pairs share entries, and related submissions may share code or model families. We treat these comparisons as descriptions of the archive. The top and top-ten counts in the file include ties at the boundary and give the original size, revised size and intersection.

[Source hashes](hashes.json) · [Paired fractions](published.json) · [Missingness, tie counts and sensitivity](native.json)

## What could an early check save?

The original [signal-fitting intervention](../paper/feasibility/README.md) required all five visible inputs to pass. An exhaustive search on visible input 3 alone rules it out. We recomputed the minimum of 308 over all 4,294,967,296 shift vectors against a passing limit of 302. The three searches including generation and checking took 3.68, 2.91 and 2.92 seconds. Compilation took 1.15 seconds. The median plus compilation was 4.07 seconds on this machine. Checking the inequality with the minimum already available averaged about 11 microseconds. Those timing measurements exclude development and the original discovery of the failing input.

In the 192-slot randomized follow-up, the 24 fitting attempts used 12,917 summed agent seconds. Only 21 made a check and none could receive an assignment. Skipping the entire task would leave at most 12,913 net serial seconds (3.59 hours) under this one-proof scenario. Concurrency prevents interpreting this as elapsed time. Skipping would also remove 23 observed grades. Keeping the trials for quality measurement saves zero agent time. Replacing them with other trials would consume resources.

We recovered positive usage counts for 21 attempts, totaling 11,481,122 reported input and 210,759 output tokens. Three attempts had unavailable or zero counts. We did not impute them or price usage. Input counts can include cached tokens. We did not count other studies that had purposes beyond assignment.

We also [searched in input order](preflight.py) without selecting the failing input in advance. Inputs 1 and 2 admitted costs of 278 and 452 against limits of 286 and 452. Input 3 required exhaustive search. We stopped there because one failure suffices. Three runs took 7.84, 7.03 and 7.03 seconds while other local searches were active. Adding 1.61 seconds of compilation to the median gives 8.64 seconds. That leaves at most 12,908 summed seconds under the same hypothetical cancellation. Neither profile measures resources saved in practice. Run `python3 -B -m extensions.preflight` to repeat the ordered search without private logs.

[Ordered timings](ordered.json) · [Timing and usage](profile.json) · [Accounting](savings.json)

## Reproduction

Run from the project root with Python 3.12 and assertions enabled. The seven result checks use released files without credentials. Only the optional fresh calculation uses NumPy and SciPy. The tests use pytest and a C++17 compiler. Profile reconstruction also requires private usage logs, a C++17 compiler and this project's fitting verifier. Timing varies by machine.

```sh
for name in rules transitions grouping rank native reversals savings; do
  python3 -B -m "extensions.$name" | cmp - "extensions/$name.json" || exit 1
done
python3 -B -m pytest -q -p no:cacheprovider extensions
```

For source reconstruction, curl downloads missing public records to grid/jobs/offline24. The downloader pins the archive revisions. Compare all hashes before continuing.

```sh
python3 -B -m extensions.sources | cmp - extensions/hashes.json
python3 -B -m extensions.native --extract | cmp - extensions/published.json
python3 -B -m extensions.fresh | cmp - extensions/fresh.csv
```
