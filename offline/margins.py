"""Recheck the matched panels under different score margins using integer costs."""

import json
from collections import Counter
from fractions import Fraction

from thresholds import Rule, check
from thresholds.validate import datasets

MARGINS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)


def state(row, points):
    g = row["greedy"]
    w = min(row["candidate"], g)
    lower = row.get("lower", 1)
    assert 1 <= lower <= w <= g
    # Zero denotes a strict gain. All positive margins include equality.
    limit = g - 1 if points == 0 else (100 - points) * g // 100
    return "feasible" if w <= limit else ("blocked" if lower > limit else "unresolved")


def classify(states, k):
    if states.count("feasible") >= k:
        return "feasible"
    if len(states) - states.count("blocked") < k:
        return "blocked"
    return "unresolved"


def counts(states):
    c = Counter(states)
    return [c[s] for s in ("feasible", "blocked", "unresolved")]


def analyze(rows, verify=False):
    assert len(rows) == 500
    out = {}
    for p in MARGINS:
        states = [state(row, p) for row in rows]
        if verify:
            rule = Rule(amount=Fraction(p, 100), strict=p == 0)
            assert states == [check(**row, rule=rule)["status"] for row in rows]
        panels = list(zip(*[iter(states)] * 5, strict=True))
        out[str(p)] = {
            "inputs": counts(states),
            "five": counts(classify(s, 5) for s in panels),
            "four": counts(classify(s, 4) for s in panels),
        }
    return out


def report(verify=False):
    _, series = datasets()
    return {name: analyze(rows, verify) for name, rows in series.items()}


if __name__ == "__main__":
    print(json.dumps(report(True), sort_keys=True, indent=2))
