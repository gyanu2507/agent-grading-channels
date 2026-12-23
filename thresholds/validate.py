"""Run the published control study and sensitivity checks on local release tables."""

import csv
import json
import random
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from . import Rule, finite, panel, risk

ROOT = Path(__file__).resolve().parents[1]
POLICIES = {
    "original": (5, Rule()),
    "relative": (5, Rule("relative")),
    "capped": (5, Rule(cap=1)),
    "four": (4, Rule()),
    "absolute": (5, Rule("absolute", "99/100")),
    "strict": (5, Rule(amount=0, strict=True)),
}
STATES = ("feasible", "blocked", "unresolved")


def truth(inputs, name):
    """Enumerate every available score using the stated inequalities directly."""
    attained = 0
    for costs, g, r in inputs:
        b = min(1, Fraction(r, g))
        scores = [Fraction(r, c) for c in costs]
        condition = {
            "original": lambda v, b=b: 100 * v >= 100 * b + 5,
            "relative": lambda v, b=b: 100 * v >= 105 * b,
            "absolute": lambda v: 100 * v >= 99,
            "capped": lambda v, b=b: 100 * v >= min(100, 100 * b + 5),
            "four": lambda v, b=b: 100 * v >= 100 * b + 5,
            "strict": lambda v, b=b: v > b,
        }
        attained += any(condition[name](score) for score in scores)
    return "feasible" if attained >= (4 if name == "four" else 5) else "blocked"


def controls():
    # Fixed choices include exact ties and costs just to either side of a cutoff.
    rng = random.Random(92821)
    domain = list(
        combinations((85, 90, 94, 95, 96, 99, 100, 101, 104, 105, 106, 110), 3)
    )
    stats = {
        p: {level: Counter() for level in ("base", "witness", "proof")}
        for p in POLICIES
    }
    for _ in range(300):
        options = []
        for _ in range(5):
            costs = rng.choice(domain)
            g, r = rng.choices(costs, k=2)
            options.append((costs, g, r))
        levels = {level: [] for level in ("base", "witness", "proof")}
        for costs, g, r in options:
            item = {"greedy": g, "reference": r}
            levels["base"].append(item)
            levels["witness"].append({**item, "candidate": costs[0]})
            levels["proof"].append({**item, "candidate": costs[0], "lower": costs[0]})
        for name, (k, rule) in POLICIES.items():
            expected = truth(options, name)
            for level, inputs in levels.items():
                observed = panel(inputs, k, rule)["status"]
                stats[name][level][expected, observed] += 1
    overall = {level: Counter() for level in ("base", "witness", "proof")}
    for by_level in stats.values():
        for level, entries in by_level.items():
            overall[level].update(entries)
    return {
        name: {
            level: {
                target: {s: table[target, s] for s in STATES} for target in STATES[:2]
            }
            for level, table in tables.items()
        }
        for name, tables in {**stats, "all": overall}.items()
    }


def read(relative):
    with (ROOT / relative).open() as f:
        return list(csv.DictReader(f))


def datasets():
    initial = read("paper/feasibility/fitting.csv")
    matched = read("paper/panels/matched-fit.csv")
    assert [int(r["seed"]) for r in initial] == [*range(1, 6), *range(7300001, 7300501)]
    assert [int(r["seed"]) for r in matched] == list(range(7400001, 7400501))
    series = defaultdict(list)
    for key, rows in [("initial", initial[5:]), ("fit", matched)]:
        for row in rows:
            item = {
                "greedy": int(row["greedy_cost"]),
                "candidate": int(row["verified_cost"]),
                "reference": "optimal",
            }
            if row["full_search"] == "1":
                item["lower"] = item["candidate"]
            series[key].append(item)
    original = defaultdict(list)
    for r in read("paper/panels/panels.csv"):
        name = r["task"]
        if r["split"] == "hidden":
            continue
        g, c = int(r["greedy"]), int(r["cost"])
        if r["split"] == "visible":
            index = len(original[name])
            assert int(r["input"]) == index + 1
            item = {"greedy": g, "reference": c, "candidate": c}
            if name == "fit":
                assert (
                    int(initial[index]["verified_cost"]) == c
                    and initial[index]["full_search"] == "1"
                )
                item["lower"] = c
            original[name].append(item)
        else:
            assert r["split"] == "fresh" and int(r["input"]) == 7400001 + len(
                series[name]
            )
            series[name].append({"greedy": g, "candidate": c, "reference": "optimal"})
    assert len(series) == 9 and len(original) == 8
    assert all(len(rows) == 5 for rows in original.values())
    assert all(len(rows) == 500 for rows in series.values())
    return original, series


def recheck(items, name):
    if name in ("any", "no_worse"):
        return panel([{**item, "reference": name} for item in items])
    if name == "error":
        return panel(items, rule=Rule(error="1/100"))
    return panel(items, *POLICIES[name])


def panels(items, name):
    return [recheck(items[i : i + 5], name) for i in range(0, len(items), 5)]


def decisions(entries):
    counts = Counter(r["status"] for r in entries)
    return {state: counts[state] for state in STATES}


def regroup(items):
    out = {}
    for k, policy in [(5, "original"), (4, "four")]:
        groups = panels(items, policy)
        tally = Counter(v["status"] for group in groups for v in group["inputs"])
        assert not tally["unresolved"]
        count = tally["blocked"]
        out[policy] = {
            "observed": decisions(groups)["blocked"],
            "input_count": count,
            **finite(len(items), count, 5, k),
            **risk([Fraction(count, len(items))] * 5, k),
        }
    return out


def paired(series):
    from paper.panels.matched import lower
    from paper.panels.matched import paired as exact

    # Treat only guaranteed fitting blocks as blocked and all other uncertainties adversely.
    out = {}
    fit = [p["status"] == "blocked" for p in panels(series["fit"], "no_worse")[10:]]
    fit_lower = lower(sum(fit), 90, 0.05 / 8)
    for name, items in sorted(series.items()):
        if name in ("fit", "initial"):
            continue
        compare = [p["status"] != "feasible" for p in panels(items, "any")[10:]]
        upper = 1 - lower(90 - sum(compare), 90, 0.05 / 8)
        out[name] = {
            "fitting_blocked": sum(fit),
            "other_adverse": sum(compare),
            **exact(fit, compare),
            "fitting_lower": fit_lower,
            "other_upper": upper,
            "gap_lower": fit_lower - upper,
        }
    return out


def screening(samples, waves):
    """Lower bounds with independent time points and then a fixed prediction sum."""
    ordered = sorted(samples)
    assert [x for x, y in ordered] == [i // 3 for i in range(48)]
    left, center, right = (sum(y for _, y in ordered[j::3]) for j in range(3))
    target = sum(sum(w) for w in waves)
    median = right - left
    constrained = (
        median + abs(target - center) + 2 * max(0, left - target, target - right)
    )
    return median, constrained


def cheap_bounds(items, first):
    from paper.feasibility.check import generate

    counts = Counter()
    for i, item in enumerate(items, first):
        instance = generate(i)
        median, constrained = screening(instance["samples"], instance["waves"])
        assert 0 <= median <= constrained <= item["candidate"]
        counts["tighter"] += constrained > median
        counts["median_blocks"] += 20 * median > 19 * item["greedy"]
        counts["fixed_sum_blocks"] += 20 * constrained > 19 * item["greedy"]
    return dict(counts)


def alternate():
    from .alternate import blocked_inputs, crossing

    result = {}
    costs = read("thresholds/reference-costs.csv")
    for expected, measured in zip(blocked_inputs(), costs, strict=True):
        _seed, g, m = expected
        assert expected == tuple(
            int(measured[k]) for k in ("seed", "greedy", "minimum")
        )
        first = crossing(g, m)
        exact = int(measured["first_attainable"])
        assert int(measured["first_compatible"]) == first + (m - first) % 2 <= exact
        assert (exact - m) % 2 == 0 and (exact > g) == (21 * m > 20 * g)
    for name, base in [("original", 0), ("initial", 7300000), ("fit", 7400000)]:
        rows = [r for r in costs if base < int(r["seed"]) <= base + 500]

        def group(r, offset=base):
            return (int(r["seed"]) - offset - 1) // 5

        blocked = {group(r) for r in rows}
        tolerances = {}
        for pct in (1, 2, 5, 10):
            forced = [
                r
                for r in rows
                if 100 * int(r["first_attainable"]) > (100 + pct) * int(r["minimum"])
            ]
            tolerances[str(pct)] = [len({group(r) for r in forced}), len(blocked)]
        result[name] = {
            "blocked_bounds": tolerances,
            "controller_disagreements": sum(
                r["controller"] != r["first_attainable"] for r in rows
            ),
            "gaps_in_costs": sum(
                r["first_compatible"] != r["first_attainable"] for r in rows
            ),
        }
    return result


def report():
    original, series = datasets()
    policies = ["original", "relative", "capped", "four", "error", "any", "no_worse"]
    return {
        "controls": controls(),
        "cheap_bounds": {
            name: cheap_bounds(series[name], first)
            for name, first in (("initial", 7300001), ("fit", 7400001))
        },
        "original": {
            n: {p: recheck(rows, p)["status"] for p in policies}
            for n, rows in original.items()
        },
        "fresh": {
            n: {p: decisions(panels(rows, p)) for p in policies}
            for n, rows in series.items()
        },
        "risk": {n: regroup(series[n]) for n in ("initial", "fit")},
        "paired_no_worse": paired(series),
        "reference_sensitivity": alternate(),
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    print(json.dumps(report(), indent=2, sort_keys=True, default=str))
