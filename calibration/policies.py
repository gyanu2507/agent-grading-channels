"""Evaluate matched budgets from precomputed streams, exposing only current prefixes."""

import itertools
import json
import random
from fractions import Fraction as F
from pathlib import Path

from .gate import panel

HERE = Path(__file__).resolve().parent
D = F(1, 20)


def allocate(rows, method, seed=None):
    if method == "equal":
        return [4] * 5
    take = [1] * 5
    rng = random.Random(seed) if method == "random" else None
    for _ in range(15):
        if rng:
            i = rng.randrange(5)
        else:
            gains = [
                1 - F(r["cal"][t - 1], r["g"]) for t, r in zip(take, rows, strict=True)
            ]
            left = [j for j in range(5) if gains[j] < D]
            i = (
                max(left, key=lambda j: (gains[j] / take[j], -take[j], -j))
                if left
                else take.index(min(take))
            )
        take[i] += 1
    assert sum(take) == 20
    return take


def hits(rows, take):
    return sum(
        20 * r["cal"][t - 1] <= 19 * r["g"] for r, t in zip(rows, take, strict=True)
    )


def oracle(rows):
    need = sorted(
        next((i for i, v in enumerate(r["cal"]) if v * 20 <= 19 * r["g"]), 99)
        for r in rows
    )
    return max(k for k in range(6) if sum(need[:k]) <= 15)


def cert(r):
    return {
        "mode": "ratio",
        "baseline": r["g"],
        "lower": r["lower"],
        "upper": min(r["upper"], r["cal"][-1], r["challenger"]),
    }


def assess(rows, take, k, rule):
    gains = [
        min(D, 1 - F(r["cal"][t - 1], r["g"])) for t, r in zip(take, rows, strict=True)
    ]
    if rule == "shared":
        gains = [sorted(gains, reverse=True)[k - 1]] * 5
    elif rule == "floor":
        gains = [d if d >= F(1, 100) else 0 for d in gains]
    elif rule == "one":
        gains = [F(1, 100)] * 5
    elif rule == "five":
        gains = [D] * 5
    elif rule == "strict":
        gains = [F(0)] * 5
    counts = [0] * 6
    for r, d in zip(rows, gains, strict=True):
        g, c = r["g"], r["challenger"]
        b = cert(r)
        l, u = b["lower"], b["upper"]
        strict = rule == "strict"
        if not d and not strict:
            continue

        def passgain(v, d=d, strict=strict):
            return v > 0 if strict else v >= d

        delta = F(1, c) - F(1, g)
        counts[0] += 1
        counts[1] += passgain(1 - F(u, g))
        counts[2] += passgain(1 - F(l, g))
        counts[3] += passgain(min(l * delta, u * delta))
        counts[4] += passgain(max(l * delta, u * delta))
        counts[5] += passgain(0)
    return [int(n >= k) for n in counts]


def study(rows):
    assert len(rows) % 5 == 0
    byset = []
    contrast = {}
    for start in range(0, len(rows), 5):
        group = rows[start : start + 5]
        row = {}
        opt = oracle(group)
        for name in ["equal", "adaptive"]:
            take = allocate(group, name)
            row[name] = hits(group, take)
            assert row[name] <= opt
            row[name + "_moves"] = [t * 16 for t in take]
            for k, rule in itertools.product(
                [4, 5], ["five", "one", "strict", "variable", "floor", "shared"]
            ):
                if name == "adaptive" and rule in ["five", "one", "strict"]:
                    continue
                key = f"{k}/{name}/{rule}"
                values = assess(group, take, k, rule)
                contrast[key] = [
                    x + y
                    for x, y in zip(contrast.get(key, [0] * 6), values, strict=True)
                ]
        randoms = [hits(group, allocate(group, "random", i)) for i in range(100)]
        assert max(randoms) <= opt
        byset.append(
            dict(
                **row,
                oracle=opt,
                random4=sum(v >= 4 for v in randoms),
                random5=sum(v >= 5 for v in randoms),
            )
        )

    def totals(k):
        x = [r["equal"] >= k for r in byset]
        y = [r["adaptive"] >= k for r in byset]
        return {
            "equal": sum(x),
            "adaptive": sum(y),
            "added": sum(b and not a for a, b in zip(x, y)),
            "lost": sum(a and not b for a, b in zip(x, y)),
            "random": sum(r[f"random{k}"] for r in byset) / 100,
            "oracle": sum(r["oracle"] >= k for r in byset),
        }

    return {
        "n": len(rows),
        "individual": panel(list(map(cert, rows)), 1, D),
        "four": totals(4),
        "five": totals(5),
        "policies": contrast,
        "sets": byset,
    }


def report():
    rows = list(map(json.loads, (HERE / "streams.jsonl").read_text().splitlines()))
    out = {}
    for name, group in itertools.groupby(rows, key=lambda r: r["family"]):
        items = list(group)
        out[name] = study(items)
        if name.startswith("wt"):
            positive = [
                {
                    **cert(r),
                    "baseline": r["g"] - 1,
                    "lower": r["lower"] - 1,
                    "upper": cert(r)["upper"] - 1,
                }
                for r in items
                if r["lower"] > 1
            ]
            out[name]["positive_only"] = panel(positive, 1, D)
    return out


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
