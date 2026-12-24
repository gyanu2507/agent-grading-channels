# A rule can cover more inputs and fewer sets

We checked the same 1,040 inputs and 208 sets under two rules. Fixed means the five-point target is attainable with an optimal reference. Adaptive means the calibration solution certifies some strictly positive margin up to five points. A set requires all five. An abstention counts against adaptive coverage even when a better calibration solution could have certified a pass.

| Unit | Both | Fixed only | Adaptive only | Neither |
| --- | ---: | ---: | ---: | ---: |
| Facility location inputs | 0 | 0 | 38 | 2 |
| Assignment inputs | 464 | 24 | 4 | 8 |
| Vertex cover inputs | 354 | 23 | 23 | 100 |
| All inputs | 818 | 47 | 65 | 110 |
| All sets | 86 | 30 | 16 | 76 |

The direction changes because the gains cluster in one small family. Facility location contributes 38 new offers but has only eight sets. In assignment the adaptive rule loses 20 sets and adds three. Vertex cover has equal individual coverage and three fewer sets in the original grouping. We cannot infer a general advantage for either rule.

Challenger passes increased by 36 in facility location and fell by two in assignment. The 36 gains came from continuing the calibration search. Requiring a minimum certified gain of one point leaves six new challenger passes and removes three earlier passes. The [paired counts](transitions.json) include minimum gains of zero through five points. Zero still requires strict improvement. We chose this paired analysis, the additional minimum gains and the grouping check after observing outcomes.

## How much does input order matter?

Holding these inputs fixed, uniformly permute each family independently and form consecutive groups of five. The expectation and standard deviation below are exact up to rounding. They describe variation over partitions of this collection. They give no sampling uncertainty for new problems.

| Family | Fixed sets, expected | Adaptive sets, expected | Adaptive minus fixed | SD of difference |
| --- | ---: | ---: | ---: | ---: |
| Facility location | 0.00 | 6.10 | 6.10 | 0.30 |
| Assignment | 88.52 | 71.74 | -16.78 | 1.65 |
| Vertex cover | 24.21 | 24.21 | 0.00 | 2.90 |
| All | 112.73 | 102.06 | -10.67 | 3.35 |

For a family of n inputs partitioned into m groups of size k, let A and B be the eligible input sets, of sizes a and b with overlap h. The number of covered groups X for A has expectation m times C(a,k)/C(n,k), where C counts combinations. Define Y for B similarly.

The same group counts for both rules if every input lies in the intersection. For two different groups, condition on how many inputs r in the first group also belong to the intersection. The first group must lie in A and the second in B. Thus

$$
E[XY]=m\frac{C(h,k)}{C(n,k)}
+m(m-1)\frac{\sum_r C(h,r)C(a-h,k-r)C(b-r,k)}{C(n,k)C(n-k,k)}.
$$

Substitute A or B for both sets to obtain the second moments. Subtract twice the cross moment and the squared difference of means to obtain the variance of Y minus X. Add independent family variances before taking the square root. The [implementation](grouping.py) uses rational arithmetic through the variance and the [test](test_followup.py) checks every ordered partition of six items into three pairs for three overlap patterns. [Full results](grouping.json) retain all six minimum gains.
