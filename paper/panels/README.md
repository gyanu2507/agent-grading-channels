# Could the other seven tasks pass?

Every other task admitted a pass on its original five visible inputs. We reran the original validators on 120 stored reference solutions and compared the resulting costs with the frozen records. All 35 visible reference solutions on the other seven tasks passed. All 80 hidden reference solutions passed when we applied the same rule retrospectively. The two original exceptions are the [proven impossible fitting targets](../feasibility/README.md).

| Task | Original visible passes | Smallest room above greedy (points) | Hidden passes | Feasible fresh sets |
| --- | ---: | ---: | ---: | ---: |
| Cache replacement | 5/5 | 20.17 | 10/10 | 10/10 |
| Compression | 5/5 | 5.67 | 10/10 | 10/10 |
| Durable writes | 5/5 | 22.09 | 10/10 | 10/10 |
| Signal fitting | 3/5 | 0.00 | 10/10 | 63/100 |
| Packing | 5/5 | 17.86 | 10/10 | 10/10 |
| Log repair | 5/5 | 15.36 | 10/10 | 10/10 |
| Routing | 5/5 | 11.80 | 10/10 | 10/10 |
| Scheduling | 5/5 | 24.59 | 10/10 | 10/10 |

The third column is the largest uniform increase over the visible greedy score that the reference itself could meet on every input. The checker required five points. On compression input 5 the threshold was 0.993266, just 0.67 points below the reference score. In the [recorded check requests](../../grid/replication/visible-replay.csv), only six of 21 attempts that checked compression qualified. A feasible threshold can still be difficult.

## Fresh inputs and the scope of the result

After the fitting study we wrote a [local exploratory plan](plan.md) for the remaining seven tasks. We generated 50 inputs per task and grouped consecutive seeds into sets of five. We retained all inputs and adapted the search to find valid solutions. We used cache interval density, local dictionary search, beam search for writes, packing by compatible categories, integer optimization of transfer windows, route exchanges and scheduling heuristics. A timeout alone gives no evidence of impossibility.

Every new input had a validated cost C at most 95% of the greedy cost G. This proves that all 70 sets admitted a pass even if a reference was suboptimal. For a positive reference cost R, the target is min(1, R/G) + 0.05.

- If R <= C, the reference itself passes because R/G <= 0.95.
- If R > C, the candidate passes because R/C - R/G >= 1 - C/G >= 0.05. Capping R/G at one only lowers the demand.

A candidate that misses this bound leaves feasibility open. The argument concerns the existence of acceptable outputs. It says nothing about finding them within the agent's time budget. With zero failures among ten independent sets, the one-sided 95% upper binomial limit for a given generator is 1 - 0.05^(1/10), or 25.9%. The tasks use different distributions. We report them separately.

## Reproduce

Use Python 3.12 from the repository root. The first two commands use only the standard library. Recomputing log repair's greedy costs requires OR-Tools 9.15.6755 in the Python environment.

```sh
python3 -B paper/panels/panel_check.py
python3 -B paper/panels/panel_check.py --verify
grid/.venv/bin/python -B paper/panels/panel_check.py --greedy
```

The first command recomputes the counts. The second regenerates all 350 inputs and validates the archived solutions. The third also checks the greedy costs. For compression, the priority queue uses the original phrase order to break ties. Replacing a phrase with a null byte cannot introduce matches, so cached gains are upper bounds. All 350 baseline costs matched separate executions of the original greedy programs.

The [table](panels.csv) lists visible input numbers and reference costs, fresh seeds and candidate costs, and just the number of successes out of ten per task for hidden inputs. The [solutions](witnesses.jsonl) are only for new synthetic inputs. No original solutions or private traces are included. The [original validator audit](../../grid/tools/check_panels.py) requires the private frozen files. Its detailed output includes hidden costs and must stay private.

The 350 new inputs add no agent trials. The 103 assignments, stopping test and randomized estimate are unchanged.
