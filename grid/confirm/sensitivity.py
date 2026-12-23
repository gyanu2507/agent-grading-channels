"""Independent conditional distribution and descriptive task and period sensitivity."""

import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent


def eligible(path, period):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    result = []
    for r in rows:
        if r["agent"] != "sol" or not r["offer"]:
            continue
        assert r["elapsed"] and r["task"] != "fit"
        y = int(float(r["elapsed"]) <= 90 and r["timeout"] == "0")
        result.append((period, r["task"], int(r["offer"]), y))
    return result


def calculate(rows):
    groups = defaultdict(list)
    for period, task, arm, y in rows:
        groups[period, task].append((arm, y))
    polynomial = Counter({0: 1})
    denominator = 1
    observed = sum(arm * y for _, _, arm, y in rows)
    effects = []
    cells = {}
    for key, g in sorted(groups.items()):
        n = len(g)
        m = sum(a for a, y in g)
        y = sum(y for a, y in g)
        yes = sum(a * y for a, y in g)
        weight = Counter(
            {
                k: comb(y, k) * comb(n - y, m - k)
                for k in range(max(0, m - (n - y)), min(m, y) + 1)
            }
        )
        assert sum(weight.values()) == comb(n, m)
        denominator *= comb(n, m)
        nxt = Counter()
        for i, x in polynomial.items():
            for j, count in weight.items():
                nxt[i + j] += count * x
        polynomial = nxt
        cells["/".join(key)] = {
            "pass": [yes, m],
            "valid": [y - yes, n - m],
            "variable": len(weight) > 1,
        }
        if 0 < m < n:
            effects.append((n, yes / m - (y - yes) / (n - m)))
    assert sum(polynomial.values()) == denominator
    center = Fraction(sum(i * c for i, c in polynomial.items()), denominator)
    p = (
        sum(
            c
            for i, c in polynomial.items()
            if abs(i - center) >= abs(observed - center)
        )
        / denominator
    )
    return {
        "n": len(rows),
        "pass_rapid": observed,
        "expected": float(center),
        "exact_p": p,
        "cells": cells,
        "variable_cells": sum(x["variable"] for x in cells.values()),
        "covered": sum(n for n, _ in effects),
        "equal_cell": mean(d for n, d in effects) if effects else None,
        "eligible_weighted": sum(n * d for n, d in effects) / sum(n for n, d in effects)
        if effects
        else None,
        "conditional_distribution": {
            str(i): v / denominator for i, v in sorted(polynomial.items())
        },
    }


def report():
    old = eligible(HERE.parent / "replication/measures.csv", "old")
    new = eligible(HERE / "measures.csv", "new")
    assert (len(old), len(new)) == (69, 175)
    current = calculate(new)
    assert (
        abs(
            current["exact_p"]
            - json.loads((HERE / "summary.json").read_text())["primary"]["exact_p"]
        )
        < 1e-14
    )
    return {
        "new": current,
        "historical_sol": calculate(old),
        "both_sol": calculate(old + new),
        "omit": {
            t: calculate([r for r in new if r[1] != t])["eligible_weighted"]
            for t in sorted({r[1] for r in new})
        },
    }


if __name__ == "__main__":
    assert __debug__
    print(json.dumps(report(), indent=2, sort_keys=True))
