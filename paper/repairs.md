# Checking a pass rule before the first trial

The same number of eligible attempts can hide a change in which tasks enter an experiment. In a replay of 192 scheduled attempts, capping the five-point target at one gave 123 eligible attempts. Reducing the margin to one point gave 122. The two rules added entirely different attempts.

## Run the check on a new task

Use positive integer costs for five inputs. Supply a valid baseline cost (`greedy`) and the cost of a valid reference solution (`reference`) for each input. A second valid solution (`candidate`) and a proved lower bound on the optimum (`lower`) are optional. All costs use the same units within an input. The tool assumes the solutions and bounds have been checked. Validate them with the task's own grader first. A solver's best known cost is an upper bound on the minimum, so putting it in `lower` without a proof can give a false impossibility.

Run this example from the repository root. The lower bounds here come from [exhaustive search](feasibility/README.md).

```sh
python3 -B paper/preflight.py <<'JSON'
[
  {"greedy":302, "reference":262, "lower":262},
  {"greedy":476, "reference":334, "lower":334},
  {"greedy":318, "reference":308, "lower":308},
  {"greedy":320, "reference":320, "lower":320},
  {"greedy":283, "reference":233, "lower":233}
]
JSON
```

For reference cost R, greedy cost G and candidate cost C, the original test requires R/C at least min(1,R/G) + 0.05. For target T, the largest passing integer cost is floor(R/T). The program uses exact fractions. A valid cost at or below the limit proves feasibility. A lower bound above it proves impossibility. Otherwise the result is unresolved. The panel test assumes one can combine valid solutions across the fixed inputs. It makes no claim about finding them within a time budget.

In the example, inputs 3 and 4 require costs of at most 302 and 304. Their minima are 308 and 320. Remove both lower bounds and the original rule returns unresolved. If the reference is suboptimal, a better solution can earn a score above one.

A ceiling of one always permits a valid reference to pass. It changes only targets above one, and it can admit greedy itself. If improvement over greedy is essential, inspect `greedy_passes_cap`. When greedy is optimal, no strict improvement is possible. Decide whether ties are acceptable before collecting data. If replacing inputs, document how that changes the task distribution.

## Which attempts would cross each threshold?

All rules require five valid outputs on the same request. Each alternative changes one aspect of the original rule. The cap limits each target to one. The one-point rule replaces 0.05 with 0.01 without a cap. Four of five keeps the five-point target on every input but allows one miss.

| Rule | Eligible of 192 | Added | Added on fitting | Earlier among the original 103 | All ten hidden targets met among additions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 103 | 0 | 0 | 0 | No additions |
| Cap at one | 123 | 20 | 20 | 0 | 19/20 |
| One point | 122 | 19 | 0 | 3 | 4/19 |
| Four of five | 116 | 13 | 0 | 2 | 5/13 |

The alternatives only relax the original rule, so a first crossing can never move later. We kept requests through the first original qualification inclusive, or through the end of execution for attempts that never qualified. That leaves 327 of 356 in-time requests and excludes all 29 later checks. Attempts with no request stay in the denominator. The results use 1,395 valid input scores. Recomputing their pass decisions with integer arithmetic matched the controller-based replay.

This comparison is exploratory. The hidden column uses final programs under the actual policy and the same original hidden targets for all groups. Tasks differ across additions and the programs may have changed since the qualifying check. Neither the quality at that check nor the effect of sending feedback earlier is observed. The original 103 assignments and randomized analysis stay fixed.

## Does each rule admit a solution?

| Rule | Original fitting set | Blocked of 100 initial fitting sets | Blocked of 100 matched fitting sets |
| --- | --- | ---: | ---: |
| Original | Blocked | 37 | 32 |
| Cap at one | Feasible | 0 | 0 |
| One point | Blocked | 12 | 9 |
| Four of five | Blocked | 2 | 3 |

The two fresh samples assume optimal references. An input certified at five points stays feasible at one. We know the exact minima on all remaining fitting inputs. Four of five fails when at least two inputs are impossible. The cap guarantees feasibility by construction. No new agent runs enter these calculations.

## Reproduce

Run `python3 -B paper/repairs.py` from the repository root. The program joins the per-request counts in [rule-replay.csv](../grid/replication/rule-replay.csv) to the original replay and final grade counts. Each row gives the in-time request position within one attempt, the number of valid outputs and the number clearing each target. The release omits objectives and program text. Regenerating these counts with [rule_replay.py](../grid/tools/rule_replay.py) also requires the private ledgers.
