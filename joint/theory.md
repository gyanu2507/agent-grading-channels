# One program, several inputs and a shared budget

Suppose each of two inputs has a passing program. If program A passes only the first and B passes only the second, a grader requiring one fixed choice cannot accept both. Even if A passes both, two three-second runs exceed a five-second total. The per-input existence argument misses both constraints.

## What the solver certifies

A set has n inputs and needs k successes. Each allowed program has a finite menu of actions on each input. The program is common to the set. Its action may depend on the input through a declared schedule. Reserve the baseline costs first. Remaining time or other additive budgets are a nonnegative integer vector B. Runs execute serially and must fit a peak memory limit H. Unselected inputs use the valid baseline at zero incremental cost. Memory shared across runs, concurrent execution or a program that cannot observe the scheduling key requires a different menu or state.

For input i let G be the baseline cost and W the action's cost, with 0 < L ≤ M ≤ U ≤ W ≤ G. M is the optimal cost and the score is M/W. The same M scores the baseline. Then

    gain = M (1/W - 1/G)
    lower gain = L (1/W - 1/G)
    upper gain = U (1/W - 1/G).

The bounds follow because the multiplier is nonnegative. A gain at the lower endpoint holds for all allowed M. If W = 95, G = 100 and M = 80, the input admits a five-point improvement but that action earns only 4.21 points. Using 1 - W/G for the action would falsely certify it.

Start with a five-point target D = 0.05 and forbid repaired margins below F = 0.01. These are design choices. The objective measures the total reduction in required score gains. It does not measure human effort or predict agent success. Discard actions with lower gain below F or peak memory above H. For a selected action with lower gain a, the largest safe target is min(D,a). Its cost in lost margin is max(0,D-a). Leave all unselected targets unchanged.

## Exact minimum over the declared menu

For a fixed program, keep the best pair (lost margin, number of changed targets) in lexicographic order for every state (inputs processed, successes, resources used). Start at zero. On each input, either skip or take one allowed action, adding its resource use and cost and counting one success. Discard over-budget states. At the end minimize over states with k successes and then over programs. Break remaining ties by resources used and a deterministic plan order.

Every transition appends a legal choice. Conversely, removing the last choice of any feasible plan gives a predecessor considered by the recurrence. Replacing a predecessor by a cheaper one at the same state cannot change its legal continuations. For each selected action, any larger margin could fail at the lower endpoint. Any smaller one increases the objective. Because skipping saves resources and all losses are nonnegative, any plan with more than k selected actions can drop extras without increasing loss. Induction therefore proves the minimum for k or more successes under these interval guarantees. The same recurrence with upper gains gives an optimistic bound. A failure there excludes this menu under the stated bounds. A lower-bound failure alone is inconclusive.

For P programs, at most A actions per input and d additive resources, a dense implementation uses O(P n k A d ∏(B_j+1)) work apart from exact arithmetic and witness storage. This is pseudopolynomial. [resources](repair.py) keeps only reached states. The one-budget version also discards a state if a cheaper or equal objective at the same count uses less budget. With one common target for all inputs the highest feasible margin is the largest threshold at which k actions still fit. [Independent enumeration](independent.py) evaluates this by taking the smallest worst reduction over selected actions, then applying that reduction to all five targets.

## Results on saved search paths

We used the 56 original groups of five from the [held-out study](../calibration/README.md). One program uses swaps, the other insertions, with one-site and two-site flips for warehouse inputs. A program can stop at any accepted move in its recorded path. Each prefix costs its full count of attempted moves, including rejects. Prefixes between improvements are dominated. The streams end after 320 and 64 moves per input respectively. The mixed comparison lets each input choose its own program. This is a post hoc oracle with known instance IDs, seeds and prefix lengths. It gives attainable schedules on the saved workloads. An online method would also have to find them. We measured moves only. The memory examples are synthetic.

| Moves per set | Quorum | Fixed five points | Fixed with mixed programs | Repaired, one program | Edited targets | Total reduction in points |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 80 | 4/5 | 32 | 36 | 37 | 6 | 6.235 |
| 160 | 4/5 | 37 | 38 | 38 | 1 | 3.201 |
| 320 | 4/5 | 37 | 38 | 38 | 1 | 3.201 |
| 80 | 5/5 | 17 | 22 | 30 | 27 | 37.300 |
| 160 | 5/5 | 27 | 29 | 30 | 4 | 5.899 |
| 320 | 5/5 | 29 | 30 | 30 | 1 | 2.148 |
| 640 | 5/5 | 29 | 30 | 30 | 1 | 1.836 |

All coverage entries count sets with a lower-bound certificate out of 56. Across the 30 certified sets at 320 moves and 5/5, the optimal repair changes only wt50 input 5, from five points to 2.852. The best uniform repair within each set costs 10.740 total points versus 2.148 for separate targets. At 4/5, only wt40 input 81 changes, to 1.799 points. Applying the best uniform repair costs 16.003 points versus 3.201. We compare on the same certifiable sets. Targets on the remaining sets stay unresolved or impossible. No one-point floor can repair an already optimal baseline.

At 320 moves and 5/5 the upper endpoint permits 40 fixed and 41 repaired sets, compared with 29 and 30 certified. The broad intervals, including a lower bound of one for quadratic assignment, limit what can be inferred. The [full results](repair.json) include both endpoints, the 64-move per-input cap, the unconstrained common-program count within recorded paths and the plans at 320 moves. Each plan entry records the zero-based input index, program (0 or 1), prefix length and target as a fraction. The blanket comparison reduces every target to one point in every certifiable group.

## Attempts to falsify the solver

The [second implementation](independent.py) checked every lower-bound decision at 320 moves against direct enumeration, retaining the earliest prefix per equal capped gain. It examined 387,669 plans for 4/5 and 525,275 for 5/5, stopping a subset search when no loss and minimum time were both achieved. It checked the returned plans against the archived costs. Both implementations share the data and assumptions. This is internal replication.

Across [250 generated menus](falsify.py), the dynamic program agreed with exhaustive enumeration on both quorums and both program restrictions in 1,000 comparisons. In the 500 common-program comparisons, ignoring the common choice falsely admitted 95 cases, ignoring total budget admitted 90 and removing the per-input cap admitted 92. The counts overlap. They describe these [synthetic controls](controls.json) only. The [tests](test_joint.py) also enumerate 120 examples with two additive resources and a serial peak bound and check the grouping distribution, tie handling, exact threshold equality and rejection of corrupted move histories.
