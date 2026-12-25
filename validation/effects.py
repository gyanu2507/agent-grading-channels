"""Exact contrasts and shared deletion reference draws for fixed outcome matrices."""

from collections import Counter
from itertools import combinations
from math import lcm
from random import Random


def contrasts(names, x, y, n, m):
    counts = Counter()
    flips = []
    material = 0
    for i, j in combinations(range(len(names)), 2):
        a, b = x[i] - x[j], y[i] - y[j]
        if a * b < 0:
            counts["reversed"] += 1
            material += 200 * abs(a) >= n and 200 * abs(b) >= m
            flips.append([i, j])
        elif a == b == 0:
            counts["tied_both"] += 1
        elif a == 0:
            counts["split_tie"] += 1
        elif b == 0:
            counts["new_tie"] += 1
        else:
            counts["same"] += 1
    assert counts.total() == len(names) * (len(names) - 1) // 2
    changes = [100 * (b / m - a / n) for a, b in zip(x, y, strict=True)]

    def top(v):
        return [names[j] for j, t in enumerate(v) if t == max(v)]

    return {
        "pairs": dict(counts),
        "initially_distinct": counts["reversed"] + counts["new_tie"] + counts["same"],
        "half_point_reversals": material,
        "leaders": [top(x), top(y)],
        "mean_change_points": round(sum(changes) / len(changes), 8),
        "score_points": [
            [k, round(100 * a / n, 8), round(100 * b / m, 8)]
            for k, a, b in zip(names, x, y, strict=True)
        ],
        "reversed_indices": flips,
    }


def summarize(values, obs):
    a = sorted(values)
    return {
        "min": round(a[0], 8),
        "max": round(a[-1], 8),
        "mean": round(sum(a) / len(a), 8),
        "lower_median": round(a[(len(a) - 1) // 2], 8),
        "at_least_observed": sum(x >= obs for x in a),
        "at_most_observed": sum(x <= obs for x in a),
        "draws": len(a),
    }


def deletion(names, rows, drop, strata=None, seed=0, reps=2000):
    n = len(rows)
    m = n - len(drop)
    assert 0 < m <= n and set(drop) < set(range(n)) and len(set(drop)) == len(drop)
    scale = lcm(*(v.denominator for row in rows for v in row))
    matrix = [[int(v * scale) for v in r] for r in rows]
    assert all(len(r) == len(names) and all(0 <= x <= scale for x in r) for r in matrix)
    x = list(map(sum, zip(*matrix, strict=True)))

    def remove(idx):
        if not idx:
            return x.copy()
        return [
            v - sum(w)
            for v, w in zip(x, zip(*(matrix[i] for i in idx), strict=True), strict=True)
        ]

    y = remove(drop)
    out = contrasts(names, x, y, n * scale, m * scale)
    if reps:
        pools = {}
        if strata is None:
            strata = ["all"] * n
        for i, k in enumerate(strata):
            pools.setdefault(k, []).append(i)
        sizes = Counter(strata[i] for i in drop)
        assert len(strata) == n
        draw = Random(seed)
        better = [(i, j) for i in range(len(x)) for j in range(len(x)) if x[i] > x[j]]
        rev = []
        changes = []
        for _ in range(reps):
            idx = [i for k in sorted(sizes) for i in draw.sample(pools[k], sizes[k])]
            v = remove(idx)
            rev.append(sum(v[i] < v[j] for i, j in better))
            changes.append(n * sum(v) - m * sum(x))
        ref = summarize(changes, n * sum(y) - m * sum(x))
        for k in ["min", "max", "mean", "lower_median"]:
            ref[k] = round(100 * ref[k] / (n * m * len(x) * scale), 8)
        out["deletion_reference"] = {
            "changes_points": ref,
            "reversals": summarize(rev, out["pairs"].get("reversed", 0)),
        }
    out["items"] = [n, m]
    return out
