"""Replace a failing terminal program with the last qualifying program on the same path."""

from collections import defaultdict
from statistics import mean

from .menus import ARMS, SCHEDULES, read, states


def path(case, k, j):
    final = j or k
    last = k if case["passing"][k] else 0
    retained = final if case["passing"][final] else last
    assert case["passing"][retained]
    return final, retained


def compare(case, table):
    grades = case["grades"]

    def change(k, j):
        f, r = path(case, k, j)
        delta = grades[r] - grades[f]
        return {
            "original": grades[f],
            "starter_fallback": grades[f if case["passing"][f] else 0],
            "protected": grades[r],
            "changed": float(r != f),
            "gain": max(0, delta),
            "loss": max(0, -delta),
            "better": float(delta > 0),
            "worse": float(delta < 0),
            "remaining_loss": float(grades[r] < grades[0]),
        }

    terminal = {}
    for k in (1, 2, 3):
        for b in ARMS:
            vals = table[b, k][2]
            rewards = {j: change(k, j) for j in vals}
            terminal[k, b] = {
                name: sum(p * rewards[j][name] for j, p in vals.items())
                for name in rewards[0]
            }
    fixed = {}
    for a, b in SCHEDULES:
        initial = table[a, 0][2]
        immediate = change(0, 0)
        fixed[a + "/" + b] = {
            name: initial[0] * x
            + sum(initial[k] * terminal[k, b][name] for k in (1, 2, 3))
            for name, x in immediate.items()
        }

    def bound(fn, metric):
        levels = {k: fn(terminal[k, b][metric] for b in ARMS) for k in (1, 2, 3)}
        return fn(
            sum(p * (levels[k] if k else grades[0]) for k, p in table[a, 0][2].items())
            for a in ARMS
        )

    worst = bound(min, "protected")
    best = bound(max, "original")
    return {
        "starter_fallback_floor": bound(min, "starter_fallback"),
        "protected_floor": worst,
        "protected_ceiling": bound(max, "protected"),
        "ordinary_ceiling": best,
        "dominates": int(worst > best + 1e-12),
        "dominated": int(bound(max, "protected") < bound(min, "original") - 1e-12),
    }, fixed


def report():
    groups = defaultdict(list)
    tags = read("external/unconstrained.json")["affected_cases"]
    omit = set(tags["visible"] + tags["hidden"])
    for (model, t, i), _, case, table, _ in states():
        item = compare(case, table)
        external = t in ("bpp", "tsp")
        labels = ["all", model, t, "external" if external else "internal"]
        if f"{t}{i:02d}" not in omit:
            labels += ["strict"]
            if external:
                labels.append("external_clean")
        for k in labels:
            groups[k].append(item)
    out = {}
    for group, rows in groups.items():
        bounds = {
            name: (sum if name in ("dominates", "dominated") else mean)(
                v[name] for v, _ in rows
            )
            for name in rows[0][0]
        }
        schedules = {
            s: {metric: mean(r[s][metric] for _, r in rows) for metric in v}
            for s, v in rows[0][1].items()
        }
        out[group] = {"n": len(rows), "bounds": bounds, "schedules": schedules}
    return out
