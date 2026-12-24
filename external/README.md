# Can the same five-point rule transfer to independent inputs?

Correction dated December 24, 2026. The original parser ignored the required edge in linhp318. We excluded that file from the ordinary routing comparison. The [corrected routing counts](unconstrained.json) supersede the routing rows in both archived CSVs. The [case audit](../live/robustness/README.md) traces the duplicate coordinates across the two agent studies.

Changing the baseline alone changed which problems could earn a pass. Under the study's rule and published optimal references, nearest neighbor allowed a pass on all 48 ordinary routing problems. Improving those tours with 2-opt made 30 targets impossible. On packing, first fit decreasing blocked all 80 uniform instances and none of the 80 triplet instances.

We applied our own eligibility test to two public libraries. These results say nothing about defects in either library's own evaluation. They add no agent runs. The [plan](plan.md) follows the original eight-task study. We fixed the sources, algorithms and analyses before calculating baseline outcomes. The two libraries are a convenience sample.

## Results

For optimum M and baseline cost G, even an optimal submission fails the five-point target when 20 M exceeds 19 G. A stronger baseline lowers G, leaving less room between its score and one. A cap of one makes every optimum eligible and can admit a baseline that is already optimal.

| Inputs | Baseline | Blocked inputs | Blocked sets of five | One point | Strict improvement | Four of five |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Routing | Nearest neighbor | 0/48 | 0% | 0% | 0% | 0% |
| Routing | Nearest neighbor then 2-opt | 30/48 | 99.50% | 28.65% | 0% | 94.14% |
| Packing | First fit decreasing | 80/160 | 97.07% | 59.30% | 17.60% | 81.65% |
| Packing | Shuffled first fit | 31/160 | 66.45% | 0% | 0% | 24.85% |
| Uniform packing | First fit decreasing | 80/80 | 100% | 86.84% | 32.99% | 100% |
| Uniform packing | Shuffled first fit | 31/80 | 92.07% | 0% | 0% | 64.75% |
| Triplet packing | Either | 0/80 | 0% | 0% | 0% | 0% |

The last four columns give the exact fraction of unordered sets of five that are blocked, rounded here to two decimals. The first of these requires five improvements of at least five percentage points. The next two require five improvements of at least one point or any positive amount. The last requires five valid results with four or more meeting the five-point target. Each set is equally likely within a row, with distinct inputs sampled without replacement. In particular, the combined packing rows allow mixed-class sets. They are not averages of the two class-specific rows.

For n inputs with b blocked, the all-five rule blocks C(n,5) minus C(n-b,5) sets, where C counts combinations. Four of five also admits b times C(n-b,4) more sets. For example, 796,344,016 of 820,384,032 packing sets fail with first fit decreasing. The sets overlap heavily. They are not independent trials.

The paired baseline changes blocked 30 previously feasible routes and restored none. Shuffling restored 49 previously blocked packing inputs and blocked no previously feasible ones. The permutation is fixed. This is not an estimate across random orders. Neither effect predicts how much effort a particular agent would need.

## What if the reference is suboptimal?

In a post hoc check, let R be the cost of any valid reference no worse than the baseline. For M ≤ R ≤ G, the largest possible improvement in score over greedy is R/M minus R/G. It is greatest at R = G. If 21 M exceeds 20 G, even this gain falls below five points. Thus all 80 packing failures under first fit decreasing and 29 of 30 routing failures after 2-opt persist for every such reference. The latter 29 alone block 99.32% of five-route sets. For shuffled first fit, 17 of the 31 blocked packing inputs remain impossible for every such reference.

The [sensitivity counts](sensitivity.csv) separate inputs that always block, inputs that change status between R = M and R = G, and inputs that always admit a pass. No probability distribution over references is assumed. This calculation does not extend to references worse than the baseline. The [derivation](../thresholds/theory.md) covers the reference assumptions in more detail.

## Inputs, references and checks

- [TSPLIB symmetric TSP archive](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/tspindex.html) and [published optimal costs](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/TSP-BEST.html). Of 111 problems, 78 use EUC_2D and 49 of these have at most 1,000 nodes. The original parser included all 49. One requires a fixed edge, leaving 48 ordinary routing problems. See G. Reinelt, [TSPLIB, a traveling salesman problem library](https://doi.org/10.1287/ijoc.3.4.376), 1991. We check each tour's membership and recompute the integer cost. A [rounding check](rounding.md) addresses a discrepancy on tsp225 and verifies that decisions survive rounding uncertainty.
- [BPPLIB](https://github.com/mdelorme2/BPPLIB/tree/fc3aa784a3b14282fc591d710f056abc1b1451c3), Falkenauer instances and the Falkenauer sheet in Instances/Solutions/Solutions.xlsx. All 160 rows match a file, have status Solved and agree on lower and upper bounds. We check the capacity bound, item identities, bin loads and cost. See M. Delorme, M. Iori and S. Martello, BPPLIB, a library for bin packing and cutting stock problems, Optimization Letters 12, 235 to 250 (2018).

We rely on the libraries' stated optima. We did not resolve either population to optimality ourselves. An independent local implementation matched all 98 routing costs with the same distance matrices and a bin-by-bin rescan matched all 320 packing assignments. The public tests include smaller exhaustive comparisons.

## Reproduction

Run in this directory to reproduce the archived 49-file routing analysis and unchanged packing counts. The extra check in the fresh calculation below regenerates the corrected routing counts.

```sh
python3 -B summarize.py
python3 -B sensitivity.py
```

In [counts.csv](counts.csv), TSP denotes routing, T denotes triplets and U denotes uniform packing. The two cost bands in each row refer to the same inputs under the two baseline algorithms. For 1 minus M/G, tie means zero, below_one is strictly between zero and one percentage point, one_to_five includes one but excludes five, and at_least_five includes five. Retaining joint counts permits paired comparisons without redistributing the source instances.

For a fresh calculation, use curl, bsdtar with RAR support, NumPy and openpyxl. The tested environment used Python 3.13.3, NumPy 2.4.6, openpyxl 3.1.5 and bsdtar 3.5.3. The script checks four source digests and reads individual archive members without unpacking them to disk. It stops if a source changes. Do not use Python's optimization flag.

```sh
d=$(mktemp -d)
python3 -B regenerate.py "$d" "$d/rebuilt.csv"
cmp counts.csv "$d/rebuilt.csv"
python3 -B unconstrained.py "$d" | cmp - unconstrained.json
python3 -B sensitivity.py --regenerate "$d" "$d/other.csv"
cmp sensitivity.csv "$d/other.csv"
python3 -B -m pytest -q -p no:cacheprovider test_external.py test_checkpoints.py
```

The separate [decision cases](checkpoints.md) use a subset of these inputs for a different experiment.
