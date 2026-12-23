# Check pass thresholds before running agents

The checker decides whether a positive integer cost target admits a valid solution given your evidence. It also estimates the risk of drawing a set with too few attainable targets. It uses Python 3.12 or newer and the standard library. The four commands run offline. Copy the `thresholds` directory into a project and run from its parent directory, or use the Python API. There is no installation step.

[Derivations and assumptions](theory.md) · [Validation on controls and benchmark data](evaluation.md) · [Machine-readable results](results.json)

## Take the checker to another machine

Run the following from the repository root. The destination must be new. Only the four runtime modules and an entry point enter the portable file. It does not include study data. Copy the generated file to any folder and run it with Python.

```sh
d=$(mktemp -d)
python3 -B -m thresholds.bundle "$d/thresholds.pyz"
python3 -I "$d/thresholds.pyz" panel thresholds/example.json
```

## Check a panel

```sh
python3 -B -m thresholds panel thresholds/example.json
```

The original fitting example returns `blocked`. At most three of the required five inputs can pass. The third input needs cost at most 302 but its proved minimum is 308. The fourth needs at most 304 but its minimum is 320.

For continuous integration, add `--require-feasible`. Exit 1 then means blocked or unresolved. Invalid requests exit 2. Without the flag, each successful calculation exits 0. Omit the filename to read standard input.

```sh
python3 -B -m thresholds panel <<'JSON'
{
  "required": 2,
  "rule": {"mode": "additive", "amount": "1/20"},
  "inputs": [
    {"greedy": 100, "reference": 99, "candidate": 95},
    {"greedy": 100, "reference": "no_worse", "lower": 96},
    {"greedy": [98, 102], "reference": [90, 99], "candidate": 94}
  ]
}
JSON
```

The first input is feasible even though the reference itself fails. The second is impossible under every reference no worse than the baseline. The third needs stronger evidence. The panel remains unresolved.

Use one object per input. All true costs are positive integers and lower is better. Supply only values that have been independently validated. The program cannot detect a fabricated certificate.

| Input | Meaning |
| --- | --- |
| `greedy` | Valid baseline cost or inclusive pair of integer bounds on it. |
| `reference` | Valid reference cost or inclusive bounds. Alternatively use `"optimal"` for the unknown true minimum, `"no_worse"` for a reference at least as good as greedy, or `"any"` for any valid reference. |
| `lower` | Proved lower bound on the minimum. Defaults to one. Never use an unsuccessful search as a lower bound. |
| `candidate` | Optional cost of another validated solution. This bounds the minimum from above. |

Each output reports the interval for the true minimum and the worst and best ratios of allowed cost to optimal cost. A null upper ratio means no finite upper limit follows from the assumptions. With exact baseline and reference costs and no measurement error, the report also gives the largest passing integer cost and whether greedy and the reference can pass. Each `feasible` label certifies existence, each `blocked` label rules it out, and `unresolved` means the supplied evidence leaves both possibilities open. Panel certification assumes valid outputs can be combined across inputs. It says nothing about an agent's time budget.

## Choose a rule

The score on a reported cost C is R/C for reference cost R. The baseline score B is min(1,R/G) for baseline cost G. Every input needs a valid output. Set `required` to the number that must meet the target. The default requires all.

| Rule field | Meaning |
| --- | --- |
| `mode` | `"additive"` uses B + amount, `"relative"` uses B times (1 + amount), and `"absolute"` uses amount alone. |
| `amount` | Defaults to 1/20. Improvements must be nonnegative. An absolute target must be positive. |
| `cap` | Optional positive ceiling on the target. The submission score remains uncapped. |
| `strict` | Use true to require a score strictly above the target. The default accepts equality. |
| `error` | Optional worst-case fractional error in the reported candidate cost, between zero inclusive and one exclusive. Calibration uncertainty belongs in the input bounds. |

Use integers, decimal strings or fractions like `"1/20"` in Python. The CLI also accepts JSON decimals. It rejects duplicate keys. The checker uses exact arithmetic, so verify equality cases against the grader if it rounds or uses floating point.

```python
from thresholds import Rule, check, panel

assert check(100, "no_worse", lower=96)["status"] == "blocked"
assert check(100, 99, candidate=95)["status"] == "feasible"
assert check(100, 99)["status"] == "unresolved"

inputs = [{"greedy": 100, "reference": "optimal", "candidate": 95}]
assert panel(inputs, rule=Rule("relative", "1/20"))["status"] == "feasible"
```

## Check shared objectives

A single output must satisfy every cost limit in the following example. Meeting each separately is insufficient. Mark `exhaustive` true only if the vectors exhaust the attainable choices. With partial evidence a miss returns unresolved.

```sh
echo '{"limits":[4,4],"candidates":[[3,5],[5,3]],"exhaustive":true}' | python3 -B -m thresholds joint
```

This returns blocked. Vector indices in successful results start at zero.

## Estimate design risk

Pass the marginal probability that each input is impossible. The result gives the independent-input probability and lower and upper bounds under arbitrary dependence. For a finite population give the number of blocked inputs and the size of a uniform draw without replacement. Both commands accept `required` as in the panel check.

```sh
echo '{"probabilities":[0.07,0.07,0.07,0.07,0.07]}' | python3 -B -m thresholds risk
echo '{"population":500,"blocked":35,"size":5}' | python3 -B -m thresholds finite
```

With 7% input risk, five independent draws give about 30.4% panel risk. Arbitrary dependence permits 7% to 35%. The uniform finite draw gives 30.5%. These calculations do not estimate the probability an agent will fail on a feasible task.
