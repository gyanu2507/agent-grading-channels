"""Check reversal size, the leading entries and sensitivity to a single entry."""

import json
from fractions import Fraction as F
from itertools import combinations

from .sources import HERE


def sensitivity(pairs):
    n = len(pairs)
    switches = []
    incident = [0] * n
    comparable = [0] * n
    total = 0
    for i, j in combinations(range(n), 2):
        a, b = pairs[i]
        x, y = pairs[j]
        if a == x or b == y:
            continue
        total += 1
        comparable[i] += 1
        comparable[j] += 1
        if (a - x) * (b - y) < 0:
            switches.append(min(abs(a - x), abs(b - y)))
            incident[i] += 1
            incident[j] += 1
    assert sum(incident) == 2 * len(switches)
    rates = [
        F(len(switches) - lost, total - dropped)
        for lost, dropped in zip(incident, comparable, strict=True)
        if dropped < total
    ]

    def leaders(col, k):
        cutoff = sorted((row[col] for row in pairs), reverse=True)[k - 1]
        return {i for i, row in enumerate(pairs) if row[col] >= cutoff}

    def overlap(k):
        before, after = leaders(0, k), leaders(1, k)
        return [len(before), len(after), len(before & after)]

    return {
        "at_least_points": {
            str(p): sum(100 * d >= p for d in switches) for p in [0, 1, 2, 5]
        },
        "top": overlap(1),
        "top_10": overlap(min(n, 10)),
        "entries_affected": sum(v > 0 for v in incident),
        "largest_incident_count": max(incident),
        "leave_one_entry_out_pct": [
            round(float(100 * f), 4) for f in (min(rates), max(rates))
        ]
        if rates
        else None,
    }


def report():
    published = json.loads((HERE / "published.json").read_text())
    return {
        k: sensitivity([(F(a), F(b)) for a, b, *_ in v["scores"]])
        for k, v in published.items()
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
