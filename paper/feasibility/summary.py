"""Recompute feasibility rates and exploratory tool activity from the small public tables."""

import csv
import json
from collections import Counter
from math import sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def wilson(x, n):
    z = 1.959963984540054
    p = x / n
    delta = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [(p + z * z / (2 * n) + sign * delta) / (1 + z * z / n) for sign in (-1, 1)]


def margin_sensitivity(sample):
    # A witness for five points also proves feasibility for every weaker demand.
    result = {}
    for points in range(6):
        blocked = []
        for i, r in enumerate(sample):
            cost, g = r["verified_cost"], r["greedy_cost"]
            if points:
                fails = 100 * cost > (100 - points) * g
                assert fails == (cost / g + points / 100 > 1)
            else:
                fails = cost == g
            if fails:
                assert r["full_search"] and r["second_search"]
                blocked.append(i)
        label = str(points) if points else "strict_improvement"
        result[label] = {
            "inputs": len(blocked),
            "panels": len({i // 5 for i in blocked}),
        }
    return result


def feasibility(rows):
    data = [{k: int(v) for k, v in r.items()} for r in rows]
    assert [d["seed"] for d in data] == list(range(1, 6)) + list(
        range(7300001, 7300501)
    )
    for r in data:
        g, c = r["greedy_cost"], r["verified_cost"]
        assert 0 < c <= g
        assert r["full_search"] in (0, 1)
        assert r["impossible"] == int(20 * c > 19 * g) == r["second_search"]
        assert r["full_search"] or not r["impossible"]
    assert all(r["full_search"] for r in data[:5])
    original = []
    for row in data[:5]:
        g, m = row["greedy_cost"], row["verified_cost"]
        original.append(
            {
                "greedy": g,
                "minimum": m,
                "threshold": m / g + 0.05,
                "max_passing_cost": 20 * m * g // (20 * m + g),
            }
        )
    sample = data[5:]
    counts = [
        sum(r["impossible"] for r in sample[j : j + 5])
        for j in range(0, len(sample), 5)
    ]
    blocked = sum(x > 0 for x in counts)
    return {
        "original": original,
        "inputs": len(sample),
        "margin_points": margin_sensitivity(sample),
        "impossible": sum(counts),
        "panels": len(counts),
        "blocked": blocked,
        "histogram": dict(sorted(Counter(counts).items())),
        "interval": wilson(blocked, len(counts)),
        "greedy_optimal": sum(r["verified_cost"] == r["greedy_cost"] for r in sample),
    }


def key(r):
    return r["agent"], r["task"], int(r["attempt"])


def actions(measures, flags):
    assigned = {key(r): r for r in measures if r["offer"]}
    assert len(assigned) == len(flags) == 103
    data = []
    for r in flags:
        m = assigned.pop(key(r))
        assert r["later_calls"] == "" or r["later_calls"].isdigit()
        rapid = m["timeout"] == "0" and float(m["elapsed"]) <= 90
        outcome = {"": "unknown", "0": "none"}.get(r["later_calls"], "later")
        data.append((m["agent"], m["offer"], rapid, outcome))
    assert not assigned

    def counts(group):
        values = Counter(v[3] for v in group)
        return dict(
            n=len(group), **{k: values[k] for k in ("none", "later", "unknown")}
        )

    a, b = [counts([v for v in data if v[1] == arm]) for arm in ("1", "0")]
    gap = a["none"] / a["n"] - b["none"] / b["n"]
    return {
        "offer": a,
        "control": b,
        "no_call_bounds": [gap - b["unknown"] / b["n"], gap + a["unknown"] / a["n"]],
        "rapid": counts([v for v in data if v[2]]),
        "other": counts([v for v in data if not v[2]]),
        "systems": {
            agent: counts([v for v in data if v[0] == agent])
            for agent in ("sol", "composer")
        },
    }


def report():
    inputs = (
        HERE
        if (HERE / "measures.csv").exists()
        else HERE.parents[1] / "grid/replication"
    )
    return {
        "fitting": feasibility(read(HERE / "fitting.csv")),
        "actions": actions(
            read(inputs / "measures.csv"), read(inputs / "post-reply.csv")
        ),
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
