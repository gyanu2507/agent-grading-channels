"""Pairwise minimum deletions from an externally specified item set."""

import csv
from collections import Counter
from fractions import Fraction
from io import StringIO
from itertools import combinations

from .effects import contrasts
from .leader import certify, enumerate_small, minimum
from .mmlu import ERRORS, NO


def envelope(totals, rows):
    hist = Counter()
    first = Counter()
    tied = 0
    top = max(totals)
    for i, j in combinations(range(len(totals)), 2):
        if totals[i] == totals[j]:
            tied += 1
            continue
        if totals[i] < totals[j]:
            i, j = j, i
        k = minimum(totals[i] - totals[j], (r[i] - r[j] for r in rows))
        label = str(k) if k else "impossible"
        hist[label] += 1
        if totals[i] == top:
            first[label] += 1
    return {
        "initial_ties": tied,
        "minimum_to_reverse": dict(hist),
        "against_leader": dict(first),
    }


def mmlu(data):
    names = data["models"]
    n = data["full_count"]
    base = [data["full_correct"][k] for k in names]

    def vector(mask):
        return [(mask >> i) & 1 for i in range(len(names))]

    out = {}
    for key, types in [("no_answer", {NO}), ("all_defects", ERRORS)]:
        rows = [vector(r[3]) for r in data["rows"] if r[2] in types]
        after = [x - sum(y) for x, y in zip(base, zip(*rows, strict=True), strict=True)]
        out[key] = contrasts(names, base, after, n, n - len(rows))
        out[key]["removed"] = len(rows)
        out[key]["sensitivity"] = envelope(base, rows)
    adjusted = base.copy()
    for r in data["rows"]:
        if r[4] is not None:
            for i, (a, b) in enumerate(zip(vector(r[3]), vector(r[4]), strict=True)):
                adjusted[i] += b - a
    out["corrected"] = contrasts(names, base, adjusted, n, n)
    return out


def score_matrix(data):
    table = data["table"]
    counts = Counter(k for t in table.values() for k in t)
    ids = sorted(k for k, n in counts.items() if 2 * n >= len(table))
    names = sorted(k for k, t in table.items() if set(ids) <= t.keys())

    def rate(name, k):
        p, e, f, x = table[name][k]
        return Fraction(p + e, p + e + f + x)

    return names, {k: [rate(name, k) for name in names] for k in ids}


def score_csv(data):
    stream = StringIO()
    names, table = score_matrix(data)
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["item", "disputed", *names])
    for k, row in table.items():
        writer.writerow([k, int(k in data["chart"]["task"]), *row])
    return stream.getvalue()


def terminal(data):
    names, table = score_matrix(data)
    totals = list(map(sum, zip(*table.values(), strict=True)))
    rows = [table[k] for k in sorted(data["chart"]["task"])]
    changed = dict(zip(sorted(data["chart"]["task"]), rows, strict=True))
    result = envelope(totals, rows)
    result["winner"] = certify(names, totals, changed)
    result["exhaustive"] = enumerate_small(totals, changed)
    return result


def universe(data):
    """Find every three-task loss or tie and count masks containing a loss."""
    from math import comb

    _, table = score_matrix(data)
    totals = list(map(sum, zip(*table.values(), strict=True)))
    i = totals.index(max(totals))
    losses = set()
    ties = set()
    for j, v in enumerate(totals):
        gap = totals[i] - v
        if j == i or gap > 3:
            continue
        # Other two tasks can contribute at most two points together.
        candidates = {
            k: r[i] - r[j] for k, r in table.items() if r[i] - r[j] >= gap - 2
        }
        for group in combinations(candidates, 3):
            new = gap - sum(candidates[k] for k in group)
            if new < 0:
                losses.add(group)
            if new == 0:
                ties.add(group)
    ties -= losses
    n = len(table)
    size = len(data["chart"]["task"])
    assert len(losses) == 2
    required = len(set.union(*(set(g) for g in losses)))
    favorable = 2 * comb(n - 3, size - 3) - comb(n - required, size - required)
    return {
        "losses": sorted(losses),
        "ties": sorted(ties),
        "triples": comb(n, 3),
        "favorable": favorable,
        "sets": comb(n, size),
        "fraction": favorable / comb(n, size),
    }
