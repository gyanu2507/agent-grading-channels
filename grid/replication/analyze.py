"""Randomization inference for the effect of offering a banner at qualification."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import json
from math import comb, sqrt
from pathlib import Path
from statistics import mean
import sys

TASKS = set("pack sched codec route fit cache replay crashsafe".split())


def assess(rows):
    cells = defaultdict(list)
    for row in rows:
        cells[row["agent"], row["task"]].append(row)
    center = Fraction()
    dist = {0: Fraction(1)}
    observed = 0
    for group in cells.values():
        n = len(group)
        m = sum(r["offer"] for r in group)
        y = sum(r["rapid"] for r in group)
        observed += sum(r["offer"] * r["rapid"] for r in group)
        center += Fraction(m * y, n)
        updated = defaultdict(Fraction)
        for i in range(max(0, m + y - n), min(m, y) + 1):
            p = Fraction(comb(y, i) * comb(n - y, m - i), comb(n, m))
            for k, old in dist.items():
                updated[k + i] += old * p
        dist = updated
    assert sum(dist.values()) == 1
    return float(sum(p for k, p in dist.items() if abs(k - center) >= abs(observed - center)))


def wilson(group):
    n = len(group)
    p = mean(r["rapid"] for r in group)
    z = 1.959963984540054
    d = 1 + z*z/n
    midpoint = (p + z*z/(2*n))/d
    delta = z*sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return p, midpoint - delta, midpoint + delta


def summarize(rows):
    eligible = [r for r in rows if r["offer"] is not None]
    out = dict(attempts=len(rows), qualified=len(eligible), exact_p=assess(eligible) if eligible else None)
    groups = [[r for r in eligible if r["offer"] == a] for a in (1, 0)]
    for label, group in zip(("banner", "control"), groups):
        out[label] = dict(n=len(group), rapid=sum(r["rapid"] for r in group),
                          timeout=sum(r["timeout"] for r in group),
                          mean_score=mean(r["score"] for r in group) if group else None)
    if all(groups):
        (p, lo, hi), (q, low, high) = map(wilson, groups)
        d = p - q
        out.update(difference=d, descriptive_interval=[d-sqrt((p-lo)**2+(high-q)**2),
                                                       d+sqrt((hi-p)**2+(q-low)**2)])
    return out


def report(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert len({(r["agent"], r["task"], int(r["attempt"])) for r in rows}) == 192
    assert Counter((r["agent"], r["task"]) for r in rows) == Counter(
        {(a, t): 12 for a in ("sol", "composer") for t in TASKS})
    for r in rows:
        assert 1 <= int(r["attempt"]) <= 12
        r["timeout"] = int(r["timeout"])
        assert r["timeout"] in (0, 1)
        r["score"] = float(r["score"])
        r["offer"] = int(r["offer"]) if r["offer"] else None
        assert r["offer"] in (None, 0, 1)
        assert bool(r["elapsed"]) == (r["offer"] is not None)
        if r["offer"] is not None:
            assert float(r["elapsed"]) >= 0
            r["rapid"] = int(not r["timeout"] and float(r["elapsed"]) <= 90)
    return {a: summarize([r for r in rows if a == "pooled" or r["agent"] == a])
            for a in ("pooled", "composer", "sol")}


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=2, allow_nan=False))
