"""Finite-slot randomization inference and sharp bounds for missing binary outcomes."""

import csv
import json
import operator
from collections import Counter, defaultdict
from functools import lru_cache, reduce
from math import comb
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(None)
def radius(a, b):
    # Absolute deviations in units of 1/(2n). Each flip has weight one or two.
    mass = Counter()
    for i in range(a + 1):
        for j in range(b + 1):
            mass[abs(2 * i - a + 4 * j - 2 * b)] += comb(a, i) * comb(b, j)
    tail = 0
    for v in sorted(mass, reverse=True):
        tail += mass[v]
        if 20 * tail > 2 ** (a + b):
            return v
    raise AssertionError


def invert(d):
    # Each pair has one observed and one unobserved contrast in {-1,0,1}.
    dp = {(0, 0): {0}}
    for x in sorted(d, key=abs, reverse=True):
        nxt = defaultdict(set)
        for y in (-1, 0, 1):
            w = abs(x - y)
            for (a, b), ss in dp.items():
                nxt[a + (w == 1), b + (w == 2)].update(s + x - y for s in ss)
        dp = nxt
    center = 2 * sum(d)
    return {
        center - z for (a, b), ss in dp.items() for z in ss if abs(z) <= radius(a, b)
    }


def bounds(rows):
    n = len(rows)
    assert n
    observed = [r for r in rows if r["initial"]]
    gain = sum(float(r["score"]) > float(r["initial"]) for r in observed)
    changed = sum(int(r["changed"]) for r in observed)

    def clip(y):
        return min(1.0, float(y))

    lo = hi = 0.0
    for r in rows:
        final = clip(r["score"])
        lo += final - (clip(r["initial"]) if r["initial"] else 1)
        hi += final - (clip(r["initial"]) if r["initial"] else 0)
    m = n - len(observed)
    return {
        "n": n,
        "missing": m,
        "improved": [gain, gain + m],
        "different": [changed, changed + m],
        "clipped_mean_gain": [lo / n, hi / n],
    }


def live(rows):
    groups = defaultdict(dict)
    for r in rows:
        key = r["case"], r["wave"]
        assert r["status"] == "complete" and r["pass"] not in groups[key]
        groups[key][r["pass"]] = int(r["elapsed"] <= 90)
    bycase = defaultdict(list)
    for (case, wave), p in groups.items():
        bycase[case].append(p[1] - p[0])
    assert all(len(v) == 3 for v in bycase.values())
    d = reduce(operator.iadd, bycase.values(), [])
    accepted = invert(d)
    means = {k: mean(v) for k, v in bycase.items()}
    omitted = [mean(z for name, z in means.items() if name != k) for k in means]
    return {
        "pairs": len(d),
        "observed": mean(d),
        "counts": [d.count(i) for i in (-1, 0, 1)],
        "accepted_numerators": sorted(accepted),
        "denominator": 2 * len(d),
        "interval": [min(accepted) / (2 * len(d)), max(accepted) / (2 * len(d))],
        "case_omission": [min(omitted), max(omitted)],
        "case_signs": Counter(
            "positive" if x > 0 else "negative" if x < 0 else "tie"
            for x in means.values()
        ),
    }


def report():
    trial = json.loads((ROOT / "live/measures.json").read_bytes())
    overlap = json.loads((ROOT / "external/unconstrained.json").read_bytes())[
        "affected_cases"
    ]
    omit = set(overlap["visible"] + overlap["hidden"])
    with (ROOT / "grid/confirm/measures.csv").open() as f:
        scheduled = list(csv.DictReader(f))
    rows = [r for r in scheduled if r["offer"]]
    assert len(rows) == 175 and len(scheduled) == 224 and len(trial) == 192
    results = {a: bounds([r for r in rows if r["offer"] == a]) for a in ["1", "0"]}
    for v in results.values():
        v["gain_rate"] = [x / v["n"] for x in v["improved"]]
    results["difference_limits"] = [
        results["1"]["gain_rate"][i] - results["0"]["gain_rate"][1 - i]
        for i in range(2)
    ]
    results["all"] = bounds(rows)
    # Under a message-only policy, eligibility precedes the intervention.
    weighted = 0
    for task in sorted({r["task"] for r in rows}):
        part = [r for r in rows if r["task"] == task]
        treated, control = [
            mean(
                int(r["timeout"] == "0" and float(r["elapsed"]) <= 90)
                for r in part
                if r["offer"] == a
            )
            for a in ("1", "0")
        ]
        weighted += len(part) * (treated - control)
    return {
        "live": live(trial),
        "disjoint_cases": live([r for r in trial if r["case"] not in omit]),
        "snapshots": results,
        "rapid_difference_eligible": weighted / len(rows),
        "rapid_difference_scheduled_if_no_other_changes": weighted / len(scheduled),
    }


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
