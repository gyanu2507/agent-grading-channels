# Check a grading rule before launching trials

Use Python 3.12 or later. The checker needs no packages, account or network access. In the repository run these commands from calibration. In the standalone ZIP run them in its top folder.

```sh
python3 -B selftest.py
python3 -B gate.py examples/noisy.json --margin 1/20 --required 2
python3 -B gate.py examples/classic.csv --format gym
python3 -B gate.py examples/wt40.csv --format cost --margin 1/20 --group-size 5
python3 -B gate.py examples/wt40.csv --format cost --margin 1/20 --group-size 5 --required 4 --corrupt 1
```

The noisy example guarantees one pass, permits two and leaves the decision unresolved. The classic control example checks five fixed-seed means against five return thresholds. The scheduling example has 19 of 25 attainable sets in file order at five of five. Regrouping the same inputs can yield 3 to 20. The last example allows one arbitrary record error across the entire file.

Pass a JSON array or use --format csv with one mode per row. Use integers or quoted decimal or fraction strings for exact comparisons. Standard input works when the filename is omitted. The margin defaults to zero, comparisons include equality by default and --strict excludes ties. Use --require-feasible in automation to exit 1 unless every requested group is certified. Bad inputs exit 2. Validate the evidence before use. The checker accepts supplied bounds and cannot tell whether a submitted cost came from a valid solution.

| Mode | Fields | Meaning |
| --- | --- | --- |
| score | lower, upper, target, optional error | Bound the best attainable higher-is-better score, with absolute error. |
| loss | lower, upper, target, optional error | Bound the lowest attainable loss, with absolute error. |
| ratio | lower, upper, baseline, optional error | Bound the positive minimum cost under optimal-reference scoring. Error is relative. |

The cost adapter accepts greedy, minimum_lower and verified_cost. The gym adapter accepts best_return, return_ceiling and reward_threshold. These adapters use zero measurement error. Keep each population in a separate call to preserve grouping restrictions. Rows must have comparable margin units. A score ceiling alone does not establish a feasible lower bound on the best score.

Without --group-size the entire file is one group. The guaranteed and possible counts include the error budget. A null guaranteed limit means no finite guarantee under that budget. A null possible limit means arbitrary errors alone could supply k passes. For grouped input, ordered_min and ordered_max apply to the given order. Status asks whether every supplied group can qualify. The min and max cover all regroupings. uniform_expected gives rational lower and upper expectations over uniformly random partitions. See [the derivation](theory.md) for assumptions and cases where the bounds are exact.
