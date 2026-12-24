# How many pairs could detect a wording effect?

Only 11 of the 96 [live pairs](../live/results.md) disagreed about finishing within 90 seconds. Six favored ALL PASS and five favored CHECK DONE. At that disagreement rate, a new study with 96 independent pairs would have about 20% power to detect a five percentage point difference. The original result leaves considerable uncertainty about small effects.

## Planning a new comparison

Assume independent pairs drawn from a stable population, a two-sided exact test at 0.05 and a probability of disagreement of 11/96. Each pair has one attempt per message. The counts are the first multiples of 32 pairs to reach each power target. We checked every smaller positive multiple. We chose this grid for planning convenience. It does not imply that 32 cases are representative.

| True absolute difference in percentage points | Power at 96 pairs | Pairs for 80% | Pairs for 90% | Attempts for 80% |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 2.9% | 9,184 | 12,224 | 18,368 |
| 2 | 4.7% | 2,336 | 3,104 | 4,672 |
| 3 | 7.9% | 1,056 | 1,408 | 2,112 |
| 5 | 20.5% | 384 | 512 | 768 |
| 8 | 56.4% | 160 | 192 | 320 |
| 10 | 83.8% | 96 | 128 | 192 |

These are total sample sizes for fresh comparisons. The existing pairs informed the scenarios. Subtracting 96 from a row and repeatedly testing the pooled data would not preserve the planned error rate. The calculations concern detection of a difference. They cannot demonstrate equivalence.

## How much the assumptions matter

All 11 discordances came from packing. In a second calculation we kept the study exactly half packing and half routing, assumed routing never disagreed, and set packing discordance to 11/48. For a five-point pooled effect the packing effect must then be ten points. The calculation gives 20.46% power at 96 pairs and the same 384 and 512 total pairs for 80% and 90% power. Zero observed routing disagreements do not establish a zero underlying rate.

| Disagreement scenario | Pairs for 80% power at 2 points | Pairs for 80% power at 5 points | Pairs for 80% at 5 points with three tests |
| --- | ---: | ---: | ---: |
| Live editing, 11/96 | 2,336 | 384 | 512 |
| Restricted menu, 89/384 | 4,640 | 768 | 1,024 |
| 25% | 5,024 | 832 | 1,088 |
| 50% | 9,920 | 1,632 | 2,144 |

The last column uses 0.05/3 for each test. The [menu comparison](../decision/results.md) concerns immediate submission with ALL PASS versus CHECK DONE. The original primary menu test compared pass with validity alone. Its endpoint and design differ from live editing. The 25% and 50% rows are hypothetical. No rates were pooled across experiments.

The study repeated each of 32 cases three times. Pairs can share inputs, hardware and model behavior. Perfectly duplicated repetitions would provide only one independent observation per case. In that extreme the five-point design would need 384 independent cases for 80% power at 11/96 discordance. Repeating each case three times would consume 2,304 attempts. The table does not estimate the true degree of dependence. Future studies should prioritize fresh cases and specify how case clustering enters the test.

## Calculation and independent check

Let q be the probability a pair disagrees and Δ the absolute difference in marginal event rates, with 0 < Δ < q. The two discordant outcomes have probabilities (q + Δ)/2 and (q − Δ)/2. At sample size n, the number of disagreements D has a binomial distribution with parameters n and q. Given D = d, the number favoring the more frequent arm is binomial with d trials and probability (1 + Δ/q)/2.

For each d, take the largest integer k whose lower binomial tail under a fair coin is at most half the significance level. If none exists, rejection is impossible. Otherwise sum the two alternative tails through k and from d − k, then average over D. The discrete cutoff can give rejection probabilities below the nominal level even for small positive effects.

[power.py](power.py) updates the conditional tails by adding one Bernoulli trial at a time. The cutoff stays fixed or rises by one, because adding one outcome can shift a count by at most one. The outer sum starts at the binomial mode and stops in each direction when relative mass falls below 1e-20. The test uses exact binomial tails, evaluated numerically. [crosscheck.py](crosscheck.py) independently uses SciPy quantiles, distribution functions and probability masses. It checks all 60 scenarios, including all smaller grid sizes, with absolute tolerance 1e-8. The tests also compare small samples with direct enumeration and the earlier [study calculator](../decision/power.py).
