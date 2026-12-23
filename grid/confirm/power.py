"""Simulate the conditional randomization test before any new agent outcomes."""

import csv
import json
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from math import comb
from pathlib import Path
from random import Random


@lru_cache(None)
def weights(n, m, y):
    bounds = range(max(0, y + m - n), min(m, y) + 1)
    return [(j, comb(y, j) * comb(n - y, m - j)) for j in bounds]


def pvalue(groups):
    dist = {0: 1}
    expected = Fraction()
    observed = 0
    for n, m, a, b in groups:
        if not n:
            continue
        y = a + b
        expected += Fraction(m * y, n)
        observed += a
        new = defaultdict(int)
        for j, w in weights(n, m, y):
            for k, c in dist.items():
                new[k + j] += c * w
        dist = new
    tail = sum(
        v for k, v in dist.items() if abs(k - expected) >= abs(observed - expected)
    )
    return tail / sum(dist.values())


def simulate(repetitions=5000):
    with (Path(__file__).resolve().parents[1] / "replication/measures.csv").open() as f:
        rows = [
            r for r in csv.DictReader(f) if r["task"] != "fit" and r["agent"] == "sol"
        ]
    q = [
        sum(r["task"] == t and bool(r["offer"]) for r in rows) / 12
        for t in sorted({r["task"] for r in rows})
    ]
    assert len(q) == 7
    out = []
    for i, (a, b) in enumerate(
        ((0.97, 0.97), (0.97, 0.90), (0.97, 0.85), (0.90, 0.98), (0.5, 0.7))
    ):
        rng = Random(610370 + i)
        rejects = 0
        for _ in range(repetitions):
            groups = []
            for rate in q:
                n = rng.binomialvariate(32, rate)
                m = rng.binomialvariate(n, 0.5)
                groups.append(
                    (n, m, rng.binomialvariate(m, b), rng.binomialvariate(n - m, a))
                )
            rejects += pvalue(groups) <= 0.05
        out.append(
            {
                "control": a,
                "offer": b,
                "simulations": repetitions,
                "rejection_rate": rejects / repetitions,
            }
        )
    return out


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
