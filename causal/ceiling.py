"""Bound the value of feedback alone with a selector that knows every hidden grade."""

from collections import defaultdict
from statistics import mean

from .menus import ARMS, read, states


def values(case, table, arms):
    grades = case["grades"]
    after = {}
    for k in (1, 2, 3):
        after[k] = {
            b: sum(q * grades[j or k] for j, q in table[b, k][2].items()) for b in arms
        }

    def evaluate(start, levels):
        return sum(
            p * (levels[k] if k else grades[0]) for k, p in table[start, 0][2].items()
        )

    flat = [
        evaluate(a, {k: d[b] for k, d in after.items()}) for a in arms for b in arms
    ]
    base = evaluate("valid", {k: d["valid"] for k, d in after.items()})

    def optimal(fn):
        levels = {k: fn(d.values()) for k, d in after.items()}
        return fn(evaluate(a, levels) for a in arms)

    return {
        "starter": grades[0],
        "base": base,
        "floor": optimal(min),
        "fixed_best": max(flat),
        "ceiling": optimal(max),
    }


def report():
    tags = read("external/unconstrained.json")["affected_cases"]
    omit = set(tags["visible"] + tags["hidden"])
    groups = defaultdict(list)
    for (model, t, i), _, case, table, _ in states():
        levels = values(case, table, ARMS)
        levels["pass_valid_only"] = values(case, table, ("pass", "valid"))["ceiling"]
        labels = ["all", model, t]
        external = t in ("tsp", "bpp")
        labels.append("external" if external else "internal")
        if f"{t}{i:02d}" not in omit:
            labels.append("strict")
            if external:
                labels.append("external_clean")
        for key in labels:
            groups[key].append(levels)
    out = {}
    for label, rows in groups.items():
        result = {k: mean(r[k] for r in rows) for k in rows[0]}
        result["n"] = len(rows)
        result["below_starter"] = sum(r["ceiling"] < r["starter"] - 1e-12 for r in rows)
        result["always_above"] = sum(r["floor"] > r["starter"] + 1e-12 for r in rows)
        result["crosses"] = sum(
            r["floor"] < r["starter"] - 1e-12 and r["ceiling"] > r["starter"] + 1e-12
            for r in rows
        )
        result["max_gain"] = max(r["ceiling"] - r["base"] for r in rows)
        out[label] = result
    return out
