# Transfer to independent optimization inputs

December 23, 2026. This plan follows the internally constructed studies. We inspected source documentation, archive listings and example reference rows before choosing these inputs. We have not computed baseline outcomes on these inputs. This tests the study's eligibility rule on independent problems. Neither library deploys this agent-facing pass rule.

## Population

Use the Heidelberg TSPLIB symmetric TSP archive, all problems with EUC_2D distances and 1 to 1,000 nodes, with optima from the Heidelberg symmetric TSP list. The size limit bounds the local search cost. Use both Falkenauer classes in BPPLIB, all 160 packing problems in the archive at fc3aa784a3b14282fc591d710f056abc1b1451c3. Require a solved status and equal published lower and upper bounds. Stop and document any missing, conflicting or malformed data before completing the analysis. Retain all eligible cases, including ties.

## Algorithms

For each route, start at node 1 and visit the nearest remaining node, breaking ties by lowest node number. Return to node 1. Round Euclidean distances to the nearest integer, rounding halves up. As a sensitivity check, improve the tour with best strictly improving 2-opt moves to a local optimum. Break move ties by the lowest pair of edge indices in tour order. For packing, use first fit in nonincreasing order of item size. As a sensitivity check, use first fit after shuffling the file order with a fresh Python random.Random(20261223) per instance. These deterministic algorithms were chosen for comparison, without tuning. Validate the tours, assignments and costs separately. Check that no valid baseline beats a published optimum.

## Analysis

Assume optimal references. For greedy or alternative baseline cost G and optimum M, the primary outcome is a blocked input under the five-point rule, 20 M > 19 G. Report totals separately for routing and packing. Also report each packing class. For a set drawn uniformly without replacement from each population, compute the exact proportion of blocked sets of five by counting combinations with at least one blocked input. No agent runs or independence assumption enter this calculation. Compare the one-point rule, any strict improvement, a ceiling of one and allowing one miss while still requiring five valid outputs. Count sets of five with at least two blocked inputs for the last rule. Count newly blocked and newly feasible inputs under the alternative baselines at five points. Do not pool populations, estimate benchmark-wide prevalence or infer an effect on agent behavior.
