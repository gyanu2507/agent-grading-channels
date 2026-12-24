"""Integer distribution of attainable sets under uniform partitioning."""

import csv
import itertools
import json
from collections import Counter
from fractions import Fraction as F
from math import comb

from .fresh import HERE
from .gate import partitions
from .policies import cert


def distribution(n, r, k, b=5):
    assert n % b == 0
    dp = Counter({(0, 0): 1})
    for j in range(n // b):
        nxt = Counter()
        for (used, passed), mass in dp.items():
            for i in range(b + 1):
                if used + i <= r <= used + i + n - (j + 1) * b:
                    nxt[used + i, passed + (i >= k)] += mass * comb(b, i)
        dp = nxt
    assert sum(dp.values()) == comb(n, r)
    return {p: F(v, comb(n, r)) for (used, p), v in dp.items()}


def evaluate(data):
    out = {}
    for k in (4, 5):
        overall = {0: F(1)}
        low = high = actual = 0
        for group in data.values():
            assert all(
                20 * r["upper"] <= 19 * r["baseline"]
                or 20 * r["lower"] > 19 * r["baseline"]
                for r in group
            )
            g = partitions(group, 5, k, "1/20")
            low += g["min"]
            high += g["max"]
            actual += g["ordered_min"]
            assert g["ordered_min"] == g["ordered_max"]
            r = sum(20 * x["upper"] <= 19 * x["baseline"] for x in group)
            pdf = distribution(len(group), r, k)
            assert (min(pdf), max(pdf)) == (g["min"], g["max"])
            assert sum(x * v for x, v in pdf.items()) == F(g["uniform_expected"][0])
            nxt = Counter()
            for x, p in pdf.items():
                for y, q in overall.items():
                    nxt[x + y] += p * q
            overall = nxt
        assert sum(overall.values()) == 1
        out[str(k)] = {
            "min": low,
            "max": high,
            "actual": actual,
            "uniform_mean": float(sum(v * p for v, p in overall.items())),
            "uniform_at_least_observed": float(
                sum(p for v, p in overall.items() if v >= actual)
            ),
            "pmf": {str(v): str(p) for v, p in overall.items()},
        }
    return out


def report():
    from thresholds.validate import datasets

    _, matched = datasets()
    del matched["initial"]
    evidence = json.loads((HERE.parent / "extensions/proofs/results.json").read_text())
    for key, r in evidence.items():
        matched["codec"][int(key) - 7400001]["lower"] = r["lower_bound"]
    initial = {
        k: [
            {
                "mode": "ratio",
                "baseline": r["greedy"],
                "lower": r.get("lower", 1),
                "upper": min(r["greedy"], r["candidate"]),
            }
            for r in values
        ]
        for k, values in matched.items()
    }
    dev = {}
    with (HERE.parent / "extensions/fresh.csv").open() as f:
        for r in csv.DictReader(f):
            dev.setdefault(r["family"], []).append(
                {
                    "mode": "ratio",
                    "baseline": int(r["greedy"]),
                    "lower": int(r["minimum"]),
                    "upper": int(r["minimum"]),
                }
            )
    rows = list(map(json.loads, (HERE / "streams.jsonl").read_text().splitlines()))
    held = {
        name: list(map(cert, a))
        for name, a in itertools.groupby(rows, key=lambda r: r["family"])
    }
    return {
        "matched": evaluate(initial),
        "development": evaluate(dev),
        "held": evaluate(held),
    }


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
