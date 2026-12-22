# Signal fitting feasibility check

This follow-up was designed after the original checker results, the ceiling replay and the discovery of the complete search counts in the fitting calibration. The plan was written locally before generating the new sample. It has no independent timestamp and is exploratory.

Check all five original visible examples with an independent integer implementation of the stated loss. Compare the exact minima to the frozen costs. Confirm against the task validator that a minimizing vector is accepted. If the references are optimal, a valid ratio cannot exceed one. With greedy cost G and optimal cost M, the target M/G + 0.05 exceeds one exactly when 20 M > 19 G.

Use the unaided original fitting generator at default settings on 500 new seeds 7300001 through 7300500 inclusive. Group the seeds in order into 100 disjoint panels of five. Do not replace any inputs. This check specifies an optimal reference, as in the original fitting calibration. An example is feasible as soon as we find a valid vector costing at most floor(19 G / 20). An infeasibility finding requires an exhaustive search. Treat equality as feasible and verify that the frozen floating-point predicate agrees at the boundary.

The primary descriptive statistic for this check is the fraction of panels with at least one impossible target. Report the individual input count as well. Give a Wilson 95% interval for the panel fraction under independent panel draws from this generator. Report how many panels fail even if the optimal program is used. Cross-check every flagged input using a second order of enumeration. Include a slow scalar comparison on smaller problems and check all witnesses using the original validator. If any input fails validation or the two implementations disagree, resolve the discrepancy and record it before reporting.

The synthetic check studies the rule. It adds no randomized agent outcomes. Results apply only to the specified generator and optimal references.
