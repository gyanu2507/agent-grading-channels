# Sensitivity to reference quality

This is a separate exploratory analysis motivated by the optimal-reference assumption. The blocked cases in the original fitting task and both synthetic studies are already known. This analysis does not change the score, the reference used in any agent trial, the seed lists or any assigned outcome.

For every fitting input proved impossible under the five-point rule with an optimal reference, fix its valid greedy cost G and proved minimum M. Find the smallest cost of an actual valid reference R for which the same M would pass the original rule. Search the finite solution space, verify objective values with the original grader, check against reduced exhaustive examples and repeat with a different grouping of waves. Record only costs. Compare exact and controller arithmetic.

For each of the two samples of 100 sets, count how many sets must remain blocked with any valid references within 1%, 2%, 5% or 10% of the minima. Give the other extreme too. The bounds describe sensitivity, not the typical performance of any reference builder. Do not weaken real reference solutions to increase eligibility. Test attainable thresholds directly.
