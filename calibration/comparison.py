"""Compare the development and held-out samples with exact grouping expectations."""

import csv
import json
from fractions import Fraction as F
from math import comb

from .fresh import HERE
from .policies import cert


def expected(n, r, k):
    return F(n, 5) * sum(
        F(comb(r, i) * comb(n - r, 5 - i), comb(n, 5)) for i in range(k, 6)
    )


def summarize(d):
    out = {}
    for k in [4, 5]:
        data = {}
        for name, rows in d.items():
            counts = {}
            for tag, values in zip(
                ("attainable", "equal_variable", "equal_five"), zip(*rows)
            ):
                n = len(values)
                counts[tag] = [
                    sum(sum(values[i : i + 5]) >= k for i in range(0, n, 5)),
                    float(expected(n, sum(values), k)),
                ]
            data[name] = counts
        out[str(k)] = data
    return out


def report():
    dev = {}
    held = {}
    with (HERE.parent / "extensions/fresh.csv").open() as f:
        for r in csv.DictReader(f):
            g, m, w = map(int, [r["greedy"], r["minimum"], r["witness"]])
            dev.setdefault(r["family"], []).append(
                [20 * m <= 19 * g, w < g, 20 * w <= 19 * g]
            )
    for r in map(json.loads, (HERE / "streams.jsonl").read_text().splitlines()):
        g, w = r["g"], r["cal"][3]
        b = cert(r)
        assert b["upper"] * 20 <= 19 * g or b["lower"] * 20 > 19 * g
        held.setdefault(r["family"], []).append(
            [20 * b["upper"] <= 19 * g, w < g, 20 * w <= 19 * g]
        )
    return {"development": summarize(dev), "held": summarize(held)}


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
