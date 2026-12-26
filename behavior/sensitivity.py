"""Assess sensitivity to repeated issues, agent composition and an unreadable history."""

import random
from collections import defaultdict
from itertools import product
from statistics import mean

from .live import BASE, P, select


def quantities(counts):
    n, a, m, b = counts

    def risk(f, g):
        return (
            a * (1 - f) ** 2 + (n - a) * f**2 + b * (1 - g) ** 2 + (m - b) * g**2
        ) / (n + m)

    return a / n - b / m, risk(P["p"], P["f"]) - risk(BASE, BASE)


def block(items, metric):
    blocks = defaultdict(lambda: [0, 0, 0, 0])
    for s, _, i, d, _, _ in items:
        if d[metric] is None:
            continue
        j = 0 if s == "p" else 2
        blocks[i][j] += 1
        blocks[i][j + 1] += d[metric]
    return [blocks[k] for k in sorted(blocks)]


def bootstrap(values, seed, reps=4000):
    rng = random.Random(seed)
    draws = []
    for _ in range(reps):
        stats = [sum(v) for v in zip(*rng.choices(values, k=len(values)), strict=True)]
        if stats[0] and stats[2]:
            draws.append(quantities(stats))
    out = []
    for a in zip(*draws, strict=True):
        x = sorted(a)
        out.append([x[len(x) // 40], x[-1 - len(x) // 40]])
    return out, len(draws)


def check(data):
    out = {}
    for l in ("verified", "pro"):
        rows = [
            (k, r)
            for k in sorted(data)
            if "_" + l + "_traj" in k
            for r in data[k]["rows"]
        ]
        items = list(select(rows))
        assert len({(r[1], r[2]) for _, r in rows}) == len(rows)
        values = block(items, "submit")
        s, n = bootstrap(values, 8213)
        t, m = bootstrap(block(items, "retry"), 8214)
        panel = {"submit": s[0], "brier": s[1], "retry": t[0], "draws": [n, m]}
        if l == "verified":
            counts = [sum(v) for v in zip(*values, strict=True)]
            choices = [quantities(counts)]
            for j, y in product((0, 2), (0, 1)):
                v = counts.copy()
                v[j] += 1
                v[j + 1] += y
                choices.append(quantities(v))
            panel["missing"] = [[min(a), max(a)] for a in zip(*choices, strict=True)]
            by_model = defaultdict(list)
            for r in items:
                by_model[r[1][1]].append(r)
            panels = [
                quantities([sum(v) for v in zip(*block(x, "submit"), strict=True)])
                for x in by_model.values()
            ]
            panel["equal_config"] = [mean(a) for a in zip(*panels, strict=True)]
        out[l] = panel
    return out
