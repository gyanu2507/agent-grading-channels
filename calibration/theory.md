# What a grading certificate guarantees

A grader accepts a result when its score clears a target by margin d. For each input i let h be the best achievable score minus its target before adding d. Treat lower-is-better losses by reversing the subtraction. The feasible set must be nonempty and its best score attained. For discrete tasks with bounded outputs this can often be checked directly. The results below concern existence. They give no guarantee that a particular search, program or agent can find a qualifying output.

## Measurement and score functions

Suppose two numbers l and u bound h. The general test needs only these bounds. Any monotone score transformation can be used if the bounds are transformed in the correct order. For a maximum score in [L,U], target t and additive score error at most e, use [L − t − e, U − t + e]. For a minimum loss use [t − U − e, t − L + e]. If the target is uncertain as well, use its upper endpoint in the lower bound and its lower endpoint in the upper bound. This relaxation can lose information when the score and target share the same error.

The ratio rule has a useful dependence. Let M be the true minimum, L ≤ M ≤ U ≤ G, with G the greedy cost. The reference equals M. The submission's score is M divided by its measured cost. The target before adding d is the smaller of one and M divided by the measured greedy cost. Both measurements can have relative error up to e < 1, with M itself exact in the numerator. For all allowed measurements,

$$
\frac{1}{1+e}-\min\left(1,\frac{U}{G(1-e)}\right)
\le h \le
\frac{1}{1-e}-\min\left(1,\frac{L}{G(1+e)}\right).
$$

For the lower bound use the optimal submission, its largest reported cost and the smallest reported greedy cost. For the upper bound no submission can report below (1 − e)M. The two endpoints are attainable if the corresponding values of M and opposite measurement errors are jointly possible. If G and M denote the same artifact scored once, the bounds remain conservative. At e = 0 this reduces to 1 − U/G and 1 − L/G. An independently verified candidate supplies U. A failed search supplies no L.

## Multiple passes and unreliable records

Suppose a set has n inputs and requires k successes. The solutions must be usable together, without contention for time or shared decisions. With an inclusive threshold, count s lower endpoints at least d and t upper endpoints at least d. With strict thresholds use greater than throughout. If up to q input records can be arbitrarily wrong, the count lies in

$$
[\max(0,s-q),\min(n,t+q)].
$$

Each bad record can change at most one decision. If outcomes can vary independently and both extremes are realizable, the bounds are sharp by changing q favorable or unfavorable records. Equivalently the guaranteed common margin is the (k + q)th largest lower endpoint, when that index exists. The possible margin uses the (k − q)th largest upper endpoint when k > q. For strict comparisons the reported value is a boundary, excluded at equality. For inclusive comparisons equality qualifies.

For a fixed partition, changing a guaranteed passing group with s successes to a failing one costs s − k + 1 edits. Turning a group with t possible successes into a potential pass costs k − t edits. Among disjoint groups, taking the cheapest edits first maximizes how many outcomes can change under one global budget. An exchange argument proves this because every changed group is worth one. Giving every group q edits instead can be much too pessimistic.

## Sharp bounds over grouping

Partition N = mb distinct inputs, r of which pass, into m groups of size b. Write X for the count of groups with at least k passes. Then

$$
\max\left(0,\left\lceil\frac{r-m(k-1)}{b-k+1}\right\rceil\right)
\le X\le \min(m,\lfloor r/k\rfloor).
$$

Every qualifying group consumes at least k successes. Allocate k to as many groups as possible, then put any remainder into unused positions to attain the upper bound. To minimize X, first fill every group up to k − 1, stopping if successes run out. Each additional qualifying group can absorb at most b − k + 1 further successes. Fill them one at a time to attain the lower bound. For uncertain counts, apply the lower formula to the guaranteed count and the upper formula to the possible count, including the global error budget.

For uniform random grouping conditional on the inputs, every size-b subset has the same probability in each position. The expectation is

$$
m\sum_{i=k}^b \binom ri \binom{N-r}{b-i}/\binom Nb.
$$

The full distribution follows by counting binary placements. Start with mass one at (0,0). Appending a group with i successes adds i to successes used and one to X if i ≥ k, with multiplier C(b,i). Retain states with r successes after m groups and divide by C(N,r). For independent within-series permutations, convolve their counts. The [calculation](ordering.py) checks total probability, the mean and both endpoints. This distribution describes rearrangements of fixed items. It does not estimate a population failure rate or account for intentionally stratified designs.

## Search effort

For fixed monotone search histories, let the first batch that certifies the desired margin on item i be aᵢ. Require at least one batch on every item. The minimum additional batches for k certificates equals the sum of the k smallest values of aᵢ − 1. Unattained margins cost infinity. Any allocation must pay these costs for its chosen items, and allocating their prefixes suffices. This gives an upper bound for any online allocation using these same histories. An online rule cannot see the future aᵢ.

These elementary results combine established order statistics, counting and worst-case bounds. The research question is how much the resulting decisions change on actual evaluation inputs.
