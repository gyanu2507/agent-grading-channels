"""Conditional repeatability of ranking changes in disjoint archived attempts."""

import hashlib
from collections import Counter
from itertools import combinations
from random import Random


def flips(x, y):
    return {
        (i, j) if a > 0 else (j, i)
        for i, j in combinations(range(len(x)), 2)
        if (a := x[i] - x[j]) * (y[i] - y[j]) < 0
    }


def split(src, draws=500, matched=None):
    table = src["table"]
    counts = Counter(k for t in table.values() for k in t)
    ids = sorted(k for k, n in counts.items() if 2 * n >= len(table))
    names = sorted(
        k
        for k, t in table.items()
        if set(ids) <= t.keys() and all(sum(t[s]) >= 4 for s in ids)
    )
    changed = {ids.index(k) for k in src["chart"]["task"]}
    assert len(ids) == 89 and len(changed) == 28
    # Uniformly permute the fixed binary outcomes. Retain two attempts per half.
    cells = [[(sum(table[n][k]), sum(table[n][k][:2])) for k in ids] for n in names]

    def sample(rng):
        x = []
        y = []
        for records in cells:
            a = []
            b = []
            for count, hits in records:
                i, j, k, l = rng.sample(range(count), 4)
                a.append((i < hits) + (j < hits))
                b.append((k < hits) + (l < hits))
            x.append(a)
            y.append(b)
        return x, y

    def compare(halves, drop):
        a, b = [
            flips(
                list(map(sum, half)),
                [sum(row) - sum(row[i] for i in drop) for row in half],
            )
            for half in halves
        ]
        return [len(a), len(b), len(a & b), len({(j, i) for i, j in a} & b)]

    rng = Random(251228)
    masks = Random(251229)
    observed = []
    reference = []
    plans = {}
    if matched:
        roster = sorted(
            (n for n, t in table.items() if set(ids) <= t.keys()),
            key=lambda n: hashlib.sha256(n.encode()).digest(),
        )
        for limit, results in matched.items():
            for fold, result in enumerate(results):
                test = roster[1 - fold :: 2]
                take = [i for i, n in enumerate(names) if n in test]
                assert len(test) == result["test_n"]
                a, b = zip(*result["pairs"], strict=True)
                plans[f"{limit} fold {fold}"] = (
                    take,
                    list(map(ids.index, a)),
                    list(map(ids.index, b)),
                    [],
                    [],
                )
    for _ in range(draws):
        halves = sample(rng)
        observed.append(compare(halves, changed))
        reference.append(compare(halves, masks.sample(range(len(ids)), len(changed))))
        for take, a, b, left, right in plans.values():
            subset = [[half[i] for i in take] for half in halves]
            left.append(compare(subset, a))
            right.append(compare(subset, b))

    def report(rows):
        a, b, overlap, opposite = map(sum, zip(*rows, strict=True))
        return {
            "mean_per_half": (a + b) / (2 * draws),
            "mean_repeat": overlap / draws,
            "mean_opposite": opposite / draws,
            "pooled_repeat_fraction": 2 * overlap / (a + b) if a + b else None,
            "repeat_range": [min(r[2] for r in rows), max(r[2] for r in rows)],
        }

    comparisons = {
        k: {"n": len(take), "changed": report(left), "control": report(right)}
        for k, (take, _, _, left, right) in plans.items()
    }
    return {
        "matched": comparisons,
        "draws": draws,
        "n": len(names),
        "changed": report(observed),
        "uniform": report(reference),
        "more_repeated": sum(
            a[2] > b[2] for a, b in zip(observed, reference, strict=True)
        ),
        "equal_repeated": sum(
            a[2] == b[2] for a, b in zip(observed, reference, strict=True)
        ),
    }
