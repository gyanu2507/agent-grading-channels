"""Follow all voluntary completion times through two minutes under fixed arm counts."""

import random
from fractions import Fraction
from math import lcm
from statistics import mean

from .analysis import panels, read, strata


def prepare(rows):
    groups = strata(rows)
    unit = lcm(*(len(g) for g in groups))
    total = 0
    blocks = []
    actions = []
    for g in groups:
        m = sum(r[1] for r in g)
        size = len(g)
        total += m * (size - m) * (unit // size)
        start = len(actions)
        blocks.append((range(start, start + size), m))
        actions.extend((r[-1], r[1], m * (unit // size)) for r in g)
    ordered = sorted((t, i, e) for i, (t, _, e) in enumerate(actions) if t <= 120)
    index = 0
    expected = 0
    grid = []
    for j, (sec, i, e) in enumerate(ordered):
        expected += e
        if j + 1 < len(ordered) and sec == ordered[j + 1][0]:
            continue
        grid.append((sec, [a[1] for a in ordered[index : j + 1]], expected))
        index = j + 1
    observed = [r[1] for r in actions]
    return blocks, unit, total, grid, observed


def maximum(grid, arm, unit):
    cumulative = 0
    best = 0
    for _, indexes, expected in grid:
        for i in indexes:
            cumulative += arm[i]
        change = abs(cumulative * unit - expected)
        best = max(best, change)
    return best


def sweep(rows, seed, reps=99999):
    blocks, unit, total, grid, arm = prepare(rows)
    score = maximum(grid, arm, unit)
    curve = []
    current = 0
    for sec, idx, expected in grid:
        current += sum(arm[i] for i in idx)
        curve.append([sec, (current * unit - expected) / total])
    area = -sum(
        delta * ((curve[j + 1][0] if j + 1 < len(curve) else 120) - sec)
        for j, (sec, delta) in enumerate(curve)
    )
    direct = 0
    for group in strata(rows):
        a, b = [[min(120, r[-1]) for r in group if r[1] == x] for x in (1, 0)]
        if a and b:
            direct += len(a) * len(b) / len(group) * (mean(a) - mean(b))
    assert abs(direct * unit / total - area) < 1e-9
    rng = random.Random(seed)
    extreme = 1
    for _ in range(reps):
        draw = [0] * len(rows)
        for choices, m in blocks:
            for i in rng.sample(choices, m):
                draw[i] = 1
        extreme += maximum(grid, draw, unit) >= score
    return {
        "observed_max": score / total,
        "first_peak": next(v for v in curve if abs(v[1]) == score / total),
        "weighted_time": area,
        "raw_time": [mean(min(120, r[-1]) for r in rows if r[1] == a) for a in (1, 0)],
        "extreme": extreme,
        "total": reps + 1,
        "p": float(Fraction(extreme, reps + 1)),
        "seed": seed,
        "curve": curve,
    }


def report():
    return sweep(panels(read())["pooled"], 2026122623)
