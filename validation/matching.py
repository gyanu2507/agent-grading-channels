"""Post hoc sensitivity with task difficulty measured on separate submissions."""

import hashlib
import json
from fractions import Fraction as F
from itertools import product
from math import lcm
from random import Random

from .effects import summarize
from .sources import HERE


def match(values, changed, limit):
    a = sorted((v, k) for k, v in values.items() if k in changed)
    b = sorted((v, k) for k, v in values.items() if k not in changed)
    cost = {(0, 0): (0, F(0), ())}
    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            if not i and not j:
                continue
            opts = []
            if i:
                opts.append(cost[i - 1, j])
            if j:
                opts.append(cost[i, j - 1])
            if i and j:
                d = abs(a[i - 1][0] - b[j - 1][0])
                if d <= limit:
                    negative, gap, pairs = cost[i - 1, j - 1]
                    opts.append(
                        (negative - 1, gap + d, (*pairs, (a[i - 1][1], b[j - 1][1])))
                    )
            cost[i, j] = min(opts)
    return cost[len(a), len(b)][2]


def evaluate(table, names, ids, changed, fold, limit):
    training = names[fold::2]
    test = names[1 - fold :: 2]

    def value(k, s):
        good, exc, fail, unknown = table[s][k]
        return F(good + exc, good + exc + fail + unknown)

    difficulty = {k: sum(value(k, s) for s in training) / len(training) for k in ids}
    pairs = match(difficulty, changed, limit)
    assert pairs
    rows = {k: [value(k, s) for s in test] for k in ids}
    scale = lcm(*(v.denominator for r in rows.values() for v in r))
    scaled = {k: [int(v * scale) for v in row] for k, row in rows.items()}
    total = list(map(sum, zip(*scaled.values(), strict=True)))
    ahead = [(i, j) for i, a in enumerate(total) for j, b in enumerate(total) if a > b]

    def count(mask):
        y = [
            v - sum(w)
            for v, w in zip(
                total,
                zip(
                    *(scaled[p[b]] for p, b in zip(pairs, mask, strict=True)),
                    strict=True,
                ),
                strict=True,
            )
        ]
        return sum(y[i] < y[j] for i, j in ahead)

    obs = count([0] * len(pairs))
    control = count([1] * len(pairs))
    rng = Random(251227)
    exact = len(pairs) <= 12
    masks = (
        product((0, 1), repeat=len(pairs))
        if exact
        else ([rng.randrange(2) for _ in pairs] for _ in range(2000))
    )
    reference = [count(mask) for mask in masks]
    return {
        "test_n": len(test),
        "distinct": len(ahead),
        "pairs": pairs,
        "mean_absolute_training_gap": float(
            sum(abs(difficulty[a] - difficulty[b]) for a, b in pairs) / len(pairs)
        ),
        "test_pass_gap_points": 100
        * sum(sum(scaled[a]) - sum(scaled[b]) for a, b in pairs)
        / (len(pairs) * len(test) * scale),
        "reversals": obs,
        "control_reversals": control,
        "exact": exact,
        "exchange": summarize(reference, obs),
    }


def main(src):
    table = src["table"]
    ids = sorted(
        k
        for k in set.union(*(set(t) for t in table.values()))
        if sum(k in t for t in table.values()) * 2 >= len(table)
    )
    assert len(ids) == 89
    names = sorted(
        (name for name, t in table.items() if set(ids) <= t.keys()),
        key=lambda n: hashlib.sha256(n.encode()).digest(),
    )
    return {
        str(limit): [
            evaluate(table, names, ids, set(src["chart"]["task"]), fold, limit)
            for fold in (0, 1)
        ]
        for limit in [F(1, 20), F(1, 10)]
    }


if __name__ == "__main__":
    print(
        json.dumps(
            main(json.loads((HERE / "trials.json").read_text())),
            sort_keys=True,
            indent=2,
        )
    )
