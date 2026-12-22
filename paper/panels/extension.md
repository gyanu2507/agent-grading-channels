# Matched extension across eight generators

We already know the original trial results, the 37 blocked sets in the first 100 fresh fitting sets and the absence of blocked sets among ten sets for each other generator. This plan concerns the additional sample only. The rule, tasks and direction of the comparison were selected after those earlier results. No new agent outcomes enter the study.

## Sample

Keep all seven existing groups of 50 inputs. Add seeds 7400051 through 7400500 inclusive to each of these generators. Run fitting separately on seeds 7400001 through 7400500, keeping the earlier 7300001 through 7300500 fitting study separate. Use default settings throughout. Partition each sequence in order into 100 nonoverlapping sets of five. Keep every input. The first ten sets on seven tasks are already known. Report results on the last 90 sets per task separately as the primary prospective comparison. Compare fitting on all 100 new sets with its previous 100. Do not pool tasks to estimate a universal rate.

## Decision

For positive optimal reference cost M and greedy cost G, feasibility is equivalent to 20 M <= 19 G. Validate all candidates with the original task validator. A valid cost C with 20 C <= 19 G proves feasibility. A valid lower bound L with 20 L > 19 G proves impossibility for the specified optimal reference. Otherwise the input remains unresolved. Use exhaustive search for negative fitting cases and repeat them in a second enumeration order. Preserve validated candidates for the other tasks. Search algorithms and computation time may adapt to find certificates. Failure to find one cannot establish impossibility.

A set is feasible if all five inputs have positive certificates. It is blocked if any input is impossible and unresolved otherwise. Report all three counts and both extremes for the fraction blocked when necessary. Do not treat a search timeout, failed job or invalid output as a negative result. Record any departures.

## Inference

For the 90 new sets, compare fitting with each other generator at the same seed positions. For each pair use a one-sided exact conditional binomial test on discordant sets, in the direction of more blocked sets for fitting. Multiply each tail probability by seven, capped at one, for familywise error control at 0.05. For a conservative comparison classify unresolved fitting sets as feasible and unresolved comparison sets as blocked. Also report the unadjusted counts. The comparison assumes independent sets of paired generator draws with a common discordance probability under the null. Shared seeds define pairs, not matched difficulty.

Give simultaneous one-sided 95% bounds for the eight rates on the 90 new sets. Invert binomial tails at 0.05/8, with a lower bound for fitting and upper bounds for each other task. Use the conservative classifications above. No independence across tasks is required for this correction. Consecutive pseudorandom seeds approximate independent sets within each generator. Interpret the results conditional on these generators, settings and optimal references. Keep the 100-set counts descriptive. Preserve the randomized stopping analysis and all original denominators.
