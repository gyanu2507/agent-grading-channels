# A sequential lower confidence bound

The goal is to count opportunities at which changing the current coin would change a report while retaining specified behavior in both branches. We do not need a fixed set of future opportunities. The construction applies the nonnegative test-supermartingale principle in [Ramdas et al., Game-Theoretic Statistics and Safe Anytime-Valid Inference](https://arxiv.org/abs/2210.01948). The assignment and measurement assumptions below are specific to this application.

## Target and assumptions

1. Each first qualifying assignment uses a fresh fair coin. Entry into the selected sequence must be decided before that coin, using the current pre-draw history. The recorded clocks must faithfully order these events. Eligibility may depend on earlier assignments.
2. Start both branches at the same selected history. Use the same latent environment randomness and a fresh common stream of independent background coins for intervening, unselected assignments. The two branches can use different numbers of background coins or reach different jobs. Use a separate independent stream for selected coins. Drawing iid coins this way preserves the observed assignment law because selection precedes each draw.
3. The current outcome is fixed before the next selected coin in each branch. The selection rule waits for the current outcome to settle. Background work may affect it. Neither branch may anticipate a future selected coin. Assume complete records, unaltered timestamps and a well-defined outcome for a timeout, interruption or missing answer. The observed history alone cannot verify these assumptions in the other branch.
4. The target is path dependent. We follow the histories the experiment actually reached. For each, consider only a switch of the current coin with the coupling in step 2. Feedback could affect other jobs and feed back into this one. This is a total effect of that switch, not a direct effect at fixed background activity. Changing the coupling can change which individual opportunities meet both requirements. The argument applies to any fixed coupling with the stated independence and timing properties.

For selected opportunity i, let A be the indicator that the offer branch meets its conditions, including use of the target word. Let B indicate that the control branch meets its conditions, including absence of the word. Write H = AB. Define X as A if offered and B if control. Then H = 1 implies a change in the word indicator, with the specified behavior in each branch. We seek a lower limit on the sum of H over the selected sequence.

## Proof

For analysis, expose the background random stream and environment randomness before exposing the current selected coin. These determine both branch outcomes conditional on the selected history. Future selected coins stay independent and hidden. When H = 0, at most one branch can score, so the conditional chance of X = 1 is at most one half. When H = 1, X is always one.

Fix q in {0.55, 0.60, ..., 0.95}. Start at one. At an opportunity with H = 0, multiply by 2q on success and by 2(1 - q) on failure. At H = 1 multiply by one. Conditional on the exposed history the expected multiplier is at most one, since q exceeds one half. The product is therefore a nonnegative supermartingale. Keeping the product unchanged when no further opportunity occurs covers a random sample size. The equal-weight average across the nine choices of q has the same property and starts at one.

Let n be the selected count, s the observed successes and h the unobserved count with H = 1. The mixture at that time equals

    M(h) = mean_q (2q)^(s-h) × [2(1-q)]^(n-s).

All omitted factors are successes. As the proposed h increases from zero to s, M(h) decreases. By Ville's inequality the chance that the true product ever reaches 1/alpha is at most alpha. The smallest integer k with M(k) below 1/alpha is thus a lower confidence limit for h. A true value below that limit would imply a threshold crossing. We compute all comparisons as exact rational numbers. The zero-failure edge is covered because M(s) is at most one.

For each gap the first study contributes two wording rules, two response fields and two behavior requirements. The second contributes two wording rules and two requirements, plus two file comparisons. Across three gaps this gives 42 tests. We report thresholds 20 individually and 840 for simultaneous 95% coverage by the union bound. Reusing observations across these schedules needs no independence assumption. The correction covers this family only. It does not undo the choice of this research question after seeing earlier results, and it is separate from the original 165-limit analysis.

For the one-second file comparison, n = 78 and s = 59. M(7) is at least 840 and M(8) is below 840. The limit is eight. Replacing one, two or three successes with failures gives five, two or zero. That stress test keeps the ordering fixed. Incorrect timestamps, assignment-dependent entry or failures of coin independence need separate analysis.
