# Causal intervals for the free-coding trials

The host independently flipped a fair coin at first qualification. One arm offered ALL PASS on qualifying checks. The other reported validity alone. We kept every assignment, including timeouts, missing receipts and interrupted grades. The effect concerns the offer, regardless of whether the agent noticed it. All coding agents saw the same conditions up to qualification within each experiment.

The [first study's measures](../grid/replication/measures.csv) cover two systems. The [additional study](../grid/confirm/results.md) used Sol only. Their original tests conditioned on task and system totals. The two-sided p-values were 0.750 and 0.534. The intervals here condition on a different margin, the total number offered the message in each population under study. The original analyses retain priority. We excluded the menu experiment and the paired study that changed the opening prompt.

## Voluntary completion within 90 seconds

Effects are offer minus control in percentage points. The individual intervals have at least 95% coverage for each fixed population under the assignment assumptions. The simultaneous column protects the four timing and four tool comparisons together by a union bound. The two combined rows reuse trials and supply no additional replication.

| Assigned population | Offer | Control | Observed difference | Individual 95% | Simultaneous 95% |
| --- | ---: | ---: | ---: | ---: | ---: |
| First study | 39/49 | 38/54 | +9.22 | -6.80 to +24.27 | -13.59 to +29.13 |
| Additional study | 75/83 | 88/92 | -5.29 | -13.14 to +2.86 | -16.57 to +5.71 |
| Both studies | 114/132 | 126/146 | +0.06 | -8.27 to +7.91 | -11.15 to +10.79 |
| Sol across both studies | 107/118 | 122/126 | -6.15 | -12.30 to +0.41 | -14.75 to +2.46 |

The combined estimate is close to zero, with appreciable uncertainty. The two systems also contributed different fractions of the two arms. Composer finished rapidly in 7/14 offers and 4/20 controls. Weighting the observed system differences by the number assigned to each system gives -1.73 points. The Composer minus Sol contrast is +36.15 points. A separate exploratory 95% interval, subtracting simultaneous 97.5% system intervals, runs from -7.11 to +69.00. The agent labels also encode software and collection periods. The data cannot establish a model-specific mechanism.

## Any subsequent tool call

A call counts only after the qualifying result block. The earlier extractor required complete alignment between recorded output and the checker ledger. Missing counts can take either binary value. The observed range assigns all missing outcomes against or in favor of the offer. The interval also accounts for randomized assignment. A call need not change code.

| Population | Known yes / assigned (missing), offer | Control | Observed range | Individual 95% | Simultaneous 95% |
| --- | ---: | ---: | ---: | ---: | ---: |
| First | 16/49 (1) | 18/54 (4) | -8.09 to +1.36 | -29.13 to +22.33 | -34.95 to +29.13 |
| Additional | 8/83 (8) | 18/92 (2) | -12.10 to -0.29 | -23.43 to +13.71 | -27.43 to +17.71 |
| Both | 24/132 (9) | 36/146 (6) | -10.59 to +0.34 | -21.58 to +12.23 | -25.18 to +16.19 |
| Sol | 13/118 (8) | 20/126 (3) | -7.24 to +1.92 | -17.62 to +12.70 | -20.49 to +16.39 |

## How the intervals work

Assume fixed binary potential outcomes, independent assignments, no cross-attempt effects and no selection on the offer. In particular, a shared service outage or quota effect could make one attempt's treatment affect another's inclusion or outcomes. Conditioning on a fixed total m among n assigned attempts gives a uniform choice of m recipients. The analysis treats the combined periods as a fixed mixture of slots, allowing effects to vary by slot. The inference does not generalize to new models or to changing the qualification rule.

Let T and C count potential successes under offer and control across all n slots. The effect is (T-C)/n. The observed successes a among m offers and b among the remaining controls each have a hypergeometric marginal distribution with population totals T and C respectively. No independence between these counts is required.

The [planned projection](free.py) retains each population total whose two inclusive tail probabilities both exceed alpha/4. Four tail events cost at most alpha. Subtract opposite endpoints for an effect interval. With missing outcomes, take the envelope across completions. The limits are monotone in the observed success count. Using both extremes protects the true completion even if missingness depends on outcomes. This method gives -9.71 to +9.35 points for rapid completion across both studies. The [full projection](free.json) also gives the intervals for tools above.

For complete timing outcomes we added a second analysis after examining the data. It follows the potential-table approach in [Exact confidence intervals for the average causal effect on a binary outcome](https://arxiv.org/abs/1509.07138). The two intervals are separate procedures. The timing table always uses the second procedure. We did not take their intersection.

1. Reserve alpha/10 for a simultaneous region for T and C using the marginal method above. For every retained pair, let k denote slots succeeding either way. The other counts are T-k, C-k and n-T-C+k. Keep only nonnegative tables consistent with the observed counts.
2. Under each table enumerate assignments with u offer-only successes, v control-only successes and z always-successes in the offer arm. The observed counts under that assignment are u+z and C-v-z. The multiplicity is the product of the four binomial coefficients for these selections and the remaining m-u-v-z never-successes.
3. Sum multiplicities where the absolute difference between the arm contrast and (T-C)/n is at least the observed deviation. Divide by the number of size-m subsets. The calculation uses integer comparisons and cumulative sums over z. Keep tables whose inclusive probability exceeds 0.9 alpha. Search inward from both ends until a retained table witnesses each endpoint. No assumption of connectedness is needed for the enclosing interval.

The true table can fall outside the marginal region with probability at most alpha/10. Its exact test can reject with probability at most 0.9 alpha. Adding those probabilities proves coverage, even with the same data in both steps. We use alpha = 0.05 individually or 0.05/8 for the simultaneous family. Exploratory selection of research questions remains outside that family.

[Endpoint witnesses and integer counts](invert.json) · [Enumeration code](invert.py) · [System contrast](systems.json) · [Brute-force checks](test_invert.py)
