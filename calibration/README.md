# When attainable inputs form unattainable tests

With the inputs and scoring rule fixed, the number of five-input sets that admit a pass can change from 10 to 43 out of 56 just by regrouping within series. We observed 41 in file order. The expectation under uniform grouping is 22.13. The difference comes from two scheduling series where related inputs appear next to one another. The earlier samples showed much smaller differences.

The [protocol](protocol.md) was pushed at revision 071679b before we scored these inputs. This is a public project record. We did not register the study with an independent service. We knew the earlier results, including the four-of-five reversal. The primary allocation comparison was a tie. The exact partition distributions, extra proof search, native audits and behavioral bounds are exploratory.

[Portable checker](toolkit.md) · [Theory and proofs](theory.md) · [Native benchmark checks](native.md) · [Behavioral bounds](behavior.md) · [Reproduction](reproduction.md)

## Which targets were possible?

The reference in this test attains the minimum cost M. The greedy baseline costs G. A valid output of cost C scores M/C. The target is M/G + 0.05, so a pass exists exactly when 20 M ≤ 19 G. We imposed this rule on public problems. The public libraries provide the inputs, not the grading policy.

| Series | Inputs | Attainable | Impossible | Sets attainable at 4/5 | Sets attainable at 5/5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uncapacitated warehouse location | 15 | 0 | 15 | 0/3 | 0/3 |
| Weighted tardiness, 40 jobs | 125 | 103 | 22 | 20/25 | 19/25 |
| Weighted tardiness, 50 jobs | 125 | 104 | 21 | 20/25 | 19/25 |
| Nugent quadratic assignment | 15 | 15 | 0 | 3/3 | 3/3 |
| Total | 280 | 222 | 58 | 43/56 | 41/56 |

Each of the 280 five-point decisions has [direct evidence](proof.json) checked against the underlying problem. The audit uses no training, model inference or human coding.

- For [warehouse location](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/uncapinfo.html), start with the cheapest single site and repeatedly add the site that most reduces total cost. Ignore capacities as instructed by the library. The [checker](proof.py) reads five decimal places as integers. Give each client j a price y(j). A facility i with fee f(i) and assignment costs c(i,j) can save at most the positive part of the sum of positive y(j) − c(i,j) over all clients minus f(i). Subtract those possible savings over all facilities from the sum of client prices. This is a lower bound because an actual open facility serves a subset of clients and pays its fee. All 15 integer bounds exceed the largest passing cost. A linear program proposed the [prices](prices.json). Verification uses only integer arithmetic.
- For [weighted tardiness](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/wtinfo.html), sort by due date with index ties. We added one unit to all costs before scoring to accommodate zero loss. Thirty-five baselines have zero raw loss and eight other targets are impossible. For a negative decision, try each possible final job within the remaining cost limit. If some job can finish last without penalty, moving it there cannot delay any other job, so only that branch is necessary. Recurse on the remaining jobs. In 206 positive cases a saved search candidate sufficed. The backward search supplied the remaining schedule on wt50 instance 29. Among 204 instances with published positive optima, 196 targets are attainable without the shift. This sensitivity omits 35 zero optima and 11 records marked best known.
- For [quadratic assignment](https://qaplib.mgi.polymtl.ca/), start with the identity permutation. The primary host failed DNS resolution. We used the [pinned mirror](https://github.com/0816keisuke/qaplib/tree/9045465b65c25230d3235f81aced5cb090a03c62/instance) and kept all 15 Nugent files of dimensions 12 through 30. We recomputed every supplied permutation's cost. The nug30 file uses the inverse mapping under our matrix convention. Inverting the permutation gives 6,124, exactly its stated cost. These solutions establish feasibility without any assumption of optimality.

The additional search used to verify decisions is separate from the fixed search budgets below. For secondary comparisons at other margins the [policy calculations](policies.json) use published warehouse values with a tolerance of 0.001 in original cost units to allow for display precision. They use a lower bound of one when the scheduling optimum is unpublished or the quadratic assignment value is only a witness. These assumptions affect uncertainty about the challenger. All original five-point decisions agree with the independent checks.

## Does reallocating the same effort help?

Each policy spends 320 attempted moves per set. Equal allocation gives each input 64. The adaptive policy gives each 16 first, then gives batches of 16 to the still-unqualified input with the highest gain per batch. Search histories are shared. No future move, minimum or challenger result enters the decision. A certificate here means an explicit solution with cost at most 95% of greedy. Finding a certificate can be harder than showing one exists with additional information.

| Required | Equal | Adaptive | Random allocation, mean | Best allocation with hindsight | Attainable from all evidence |
| --- | ---: | ---: | ---: | ---: | ---: |
| Four of five, primary | 40 | 40 | 39.86 | 41 | 43 |
| Five of five, secondary | 38 | 40 | 35.70 | 40 | 41 |

Both policies certified exactly the same 40 sets on the primary outcome. For five of five, adaptive allocation gained one set in each scheduling series and lost none. It reached the maximum possible on those particular search histories and batch sizes. The random comparator uses 100 fixed seeds. Its totals are means over 56 sets. Effort counts proposed moves, including repeats and invalid empty selections. It does not equalize runtime across families.

A different challenger uses insertions instead of transpositions and two site toggles instead of one. It has 64 attempts per input. The four-of-five fixed five-point rule permits 35 to 41 challenger successes under the available cost bounds. Equal allocation with individual variable margins permits 34 to 40. A shared margin permits 35 to 41. No baseline passes. These ranges cannot establish a challenger advantage.

[Policies](policies.json) lists each comparison as six counts in order. They are sets offered, minimum and maximum attainable, minimum and maximum challenger passes, and baseline passes. Fixed rules always offer a target even when impossible. The individual fields use k = 1 to report counts, so read guaranteed and possible as input totals. A certificate concerns existence, not a promise that the calibration solution itself will pass.

## A reversal that did not replicate

The previous adaptive rule asks for a positive gain up to the smaller of five points and 1 − W/G, where W is the best calibration cost. It abstains if W ≥ G. Here we use the equal allocation W for the held-out comparison. The comparison below asks how often adaptive offers exist versus how often the fixed target is mathematically attainable. Those are different information requirements.

| Sample | Fixed 4/5 | Variable 4/5 | Fixed 5/5 | Variable 5/5 |
| --- | ---: | ---: | ---: | ---: |
| Earlier 1,040 inputs | 164/208 | 168/208 | 116/208 | 102/208 |
| Held-out 280 inputs | 43/56 | 42/56 | 41/56 | 39/56 |

The earlier reversal did not repeat in the held-out series. The [paired comparisons](comparison.json) include uniform regrouping expectations. Challenger programs and calibration procedures differ across collections. The collections are not interchangeable samples of one population.

## How much does grouping matter?

We kept each family and size separate and used the observed five-point decisions. The ranges are exact over all rearrangements within each series. The expectation assumes independent uniform permutations within series. File order was fixed, so the distribution is a sensitivity analysis, not a test for intentional selection.

| Collection | Required | Observed | Uniform mean | Minimum to maximum |
| --- | ---: | ---: | ---: | ---: |
| Matched | 5/5 | 765 | 766.49 | 762 to 792 |
| Matched | 4/5 | 797 | 795.81 | 782 to 800 |
| Earlier development | 5/5 | 116 | 112.73 | 88 to 172 |
| Earlier development | 4/5 | 164 | 163.62 | 133 to 194 |
| Held out | 5/5 | 41 | 22.13 | 10 to 43 |
| Held out | 4/5 | 43 | 42.80 | 32 to 53 |

The scheduling library groups five problems per pair of generation parameters. In both series the blocked inputs occupy just six groups out of 25. The warehouse and assignment families have uniform decisions, so rearranging them has no effect. Relaxing the rule to four removes most of the difference between observed and expected coverage here, but the attainable range is still wide. Changing k also changes what passing means.

The [exact distributions](ordering.json) use disjoint groups without replacement. The [checker](gate.py) reports what happens under supplied ordering, unrestricted regrouping, random grouping and a global budget of unreliable records. These calculations quantify the consequences of a chosen construction rule. They do not measure model performance.
