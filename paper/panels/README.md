# Can an optimal solver earn a pass?

December 24 follow-up. The [compression proofs](../../extensions/proofs/README.md) resolved all three open sets as blocked under optimal references. The original counts and planned comparison below record what was known at the time. The conservative test already counted those sets as blocked.

Signal fitting had 32 blocked sets out of 100 in the matched extension. An [earlier sample](../feasibility/README.md) had 37 out of 100. We verified that 697 of 700 sets from the other seven generators admitted a pass. Three compression sets remain unresolved.

| Task | Original visible passes | Margin in points | Hidden passes | Feasible sets | Blocked | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cache replacement | 5/5 | 20.17 | 10/10 | 100 | 0 | 0 |
| Compression | 5/5 | 5.67 | 10/10 | 97 | 0 | 3 |
| Durable writes | 5/5 | 22.09 | 10/10 | 100 | 0 | 0 |
| Signal fitting | 3/5 | 0.00 | 10/10 | 68 | 32 | 0 |
| Packing | 5/5 | 17.86 | 10/10 | 100 | 0 | 0 |
| Log repair | 5/5 | 15.36 | 10/10 | 100 | 0 | 0 |
| Routing | 5/5 | 11.80 | 10/10 | 100 | 0 | 0 |
| Scheduling | 5/5 | 24.59 | 10/10 | 100 | 0 | 0 |

We checked all 120 saved reference solutions with their original validators. The margin column gives the largest uniform increase over the visible greedy scores the references themselves could meet. The checker required five points. On compression input 5, the threshold was 0.993266, just 0.67 points below the reference score. Only six of 21 attempts that [checked compression](../../grid/replication/visible-replay.csv) qualified. Hidden passes use a retrospective application of the rule. The final three columns cover 100 new sets per task.

## What we knew when we chose the comparison

The initial fitting study used seeds 7300001 through 7300500. The next [exploratory check](plan.md) used seeds 7400001 through 7400050 on each other task. All 70 sets of five were feasible. We then [published the extension plan](https://github.com/gyanu2507/agent-grading-channels/blob/3ad3a4b976e60946ecffd17593630ddbb7ee33f2/paper/panels/extension.md) before generating the remaining 450 inputs per task and a new fitting sample of 500 inputs.

All eight tasks now have 100 disjoint sets of five at seeds 7400001 through 7400500. We retained every input. Only the last 90 sets per task enter the planned comparisons. Sets with the same index share seed numbers. They need not have equal difficulty.

## Results on the 90 new sets

Fitting blocked 28 of 90 sets. Compression had 87 feasible sets and three unresolved ones. Each of the six remaining generators had 90 feasible sets. We counted all three unresolved sets as blocked for the comparisons. Two shared their index with a blocked fitting set. Testing all eight possible classifications confirmed this choice gave the largest one-sided probability.

| Comparator | Only fitting blocked | Only comparator blocked | Adjusted p | Upper limit on comparator rate | Lower limit on excess fitting rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Compression | 26 | 1 | 0.00000146 | 11.4% | 8.2 points |
| Each other task | 28 | 0 | 0.0000000261 | 5.5% | 14.1 points |

The exact conditional test uses a fair binomial tail on discordant pairs under equal marginal rates. Multiply each probability by seven and cap at one. Separately, inverting binomial tails at 0.05/8 gives simultaneous one-sided 95% bounds on eight rates. The fitting lower limit is 19.6%. Subtract each upper limit from this lower limit before rounding. The inference assumes independent paired sets within each comparison. Both corrections allow dependence across tasks. The findings concern these generators at their default settings under optimal references. The experiment adds no agent trials and leaves the original 103 randomized assignments unchanged.

## How to establish feasibility

Let G be the greedy cost and M the positive minimum. When the reference attains M, feasibility requires and suffices that 20 M <= 19 G. We checked every negative fitting result by exhaustive enumeration twice, with different groupings of the eight waves.

A valid solution costing C <= 0.95 G proves a pass is possible for any positive feasible reference cost R. The target is min(1, R/G) + 0.05. If R <= C, the reference itself passes. Otherwise R/C - R/G >= 1 - C/G >= 0.05, so the candidate passes. A missed cost bound alone cannot prove impossibility. The [three unresolved cases](compression.md) include their candidate costs and independently checkable lower bounds.

We adapted the search to find solutions. We used interval density for cache replacement, local dictionary search for compression, batching and beam search for durable writes, category-aware packing, integer optimization of transfer windows, route exchanges and scheduling heuristics. We corrected a compression search assumption about overlapping matches within a header and reran it without changing the input generator, task validator or rule. The three unresolved cases also received three runs each of the original solver with search seeds 734 to 736 and 65 seconds requested per run. The archive measures feasibility. It cannot establish how long an agent would have taken to find a solution.

## Reproduce

Run from the repository root with Python 3.12. The first three commands use the standard library. Recomputing greedy costs requires OR-Tools 9.15.6755 for log repair. Repeating the exhaustive fitting search needs a C++17 compiler.

```sh
python3 -B paper/panels/matched.py
python3 -B paper/panels/codec_bound.py
python3 -B paper/panels/panel_check.py --verify --workers 4
grid/.venv/bin/python -B paper/panels/panel_check.py --greedy --workers 4
d=$(mktemp -d)
c++ -O3 -std=c++17 paper/feasibility/search.cpp -o "$d/search"
grid/.venv/bin/python -B paper/feasibility/check.py "$d/search" --matched --repository --workers 4 --output "$d/matched.csv"
cmp paper/panels/matched-fit.csv "$d/matched.csv"
```

The [table](panels.csv) lists visible input numbers and reference costs, fresh seeds and candidate costs, and only aggregate hidden counts. On fresh rows a zero in accepted means unresolved. The [3,500 candidates](witnesses.jsonl) cover only fresh synthetic inputs. For compression, a priority queue uses the original phrase order to break ties. Replacing a phrase with a null byte cannot introduce matches, so cached gains are upper bounds. The first 50 compression costs and all three unresolved cases also matched separate executions of the original baseline.

The [matched fitting data](matched-fit.csv) use the same fields as the initial fitting study. A nonexhaustive cost is an upper bound on the optimum. The [original validator audit](../../grid/tools/check_panels.py) requires the frozen private files. Its detailed output includes hidden costs and must stay private.
