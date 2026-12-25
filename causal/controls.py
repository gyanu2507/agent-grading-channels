"""Compare rollback with stopping before a draw and random rollback after an edit."""

from collections import defaultdict
from statistics import mean

from .menus import ARMS, SCHEDULES, read, states
from .transfer import grades


def stop(case, table):
    g = case["grades"]
    continuation = {0: g[0]}
    for k in (1, 2, 3):
        continuation[k] = max(
            g[k],
            *(sum(p * g[j or k] for j, p in table[b, k][2].items()) for b in ARMS),
        )
    return max(
        g[0],
        *(sum(p * continuation[k] for k, p in table[a, 0][2].items()) for a in ARMS),
    )


def match(case, table, a, b):
    g, passes = case["grades"], case["passing"]
    # Within a stratum the last edit has the same prefix and backup program.
    strata = defaultdict(list)
    initial = table[a, 0][2]
    for k in (1, 2, 3):
        for j, q in table[b, k][2].items():
            prefix = k if j else 0
            strata[prefix].append((initial[k] * q, j or k))
    base = initial[0] * g[0]
    blind = selected = rate = 0.0
    for prefix, rows in strata.items():
        backup = prefix if passes[prefix] else 0
        mass = sum(p for p, _ in rows)
        if not mass:
            continue
        failed = sum(p for p, f in rows if not passes[f])
        rate += failed
        for p, f in rows:
            base += p * g[f]
            change = p * (g[backup] - g[f])
            blind += change * (failed / mass)
            if not passes[f]:
                selected += change
    return {
        "base": base,
        "rate": rate,
        "blind_gain": blind,
        "selected_gain": selected,
        "selection": selected - blind,
    }


def report():
    costs = read("causal/costs.json")
    groups = defaultdict(list)
    for (_, t, i), _, case, table, _ in states():
        panels = [(case, ("original", t))]
        if t in ("tsp", "bpp"):
            rows = [(r[-3], r[-2]) if t == "tsp" else (r[-2], r[-1]) for r in costs[t]]
            panels.append((dict(case, grades=grades(t, i, rows)), ("fresh_" + t,)))
        for c, labels in panels:
            stats = {a + "/" + b: match(c, table, a, b) for a, b in SCHEDULES}
            ceiling = stop(c, table)
            for label in labels:
                groups[label].append((ceiling, stats))
    out = {}
    for label, rows in groups.items():
        agg = {
            s: {k: mean(d[s][k] for _, d in rows) for k in sample}
            for s, sample in rows[0][1].items()
        }
        out[label] = {
            "n": len(rows),
            "stop_ceiling": mean(v for v, _ in rows),
            "schedules": agg,
        }
    return out
