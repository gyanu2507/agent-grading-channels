"""Change the hidden payoffs while holding the agent's information fixed."""

from collections import defaultdict
from statistics import mean

from external.checkpoints import params, variant

from .menus import read, states
from .rollback import compare


def grades(task, i, rows):
    p = params(task, i)
    return [mean(opt / cost[j] for opt, cost in rows) for j in [p, -3, -2, -1]]


def audit(group, rows):
    store = []
    for (_, t, i), case, table in group:
        assert variant(t, params(t, i)) == case["variant"]
        payoff = grades(t, i, rows)
        bounds, fixed = compare(dict(case, grades=payoff), table)
        store.append((bounds, fixed["valid/valid"], payoff[0]))
    out = {
        k: mean(b[k] for b, _, _ in store)
        for k in [
            "ordinary_ceiling",
            "starter_fallback_floor",
            "protected_floor",
            "protected_ceiling",
        ]
    }
    out["n"] = len(group)
    out["starter"] = mean(s for _, _, s in store)
    out["gap"] = out["protected_floor"] - out["ordinary_ceiling"]
    out["dominates"] = sum(b["dominates"] for b, _, _ in store)
    out["valid"] = {k: mean(f[k] for _, f, _ in store) for k in store[0][1]}
    out["valid"]["delta"] = out["valid"]["protected"] - out["valid"]["original"]
    return out


def report():
    costs = read("causal/costs.json")
    tags = read("external/unconstrained.json")["affected_cases"]
    omit = set(tags["visible"] + tags["hidden"])
    groups = defaultdict(list)
    for key, _, case, table, _ in states():
        _, t, i = key
        if t not in ("tsp", "bpp"):
            continue
        groups[t].append((key, case, table))
        if t == "tsp" and f"tsp{i:02d}" not in omit:
            groups["tsp_clean"].append((key, case, table))
    out = {}
    for label, group in groups.items():
        task = label.split("_")[0]
        records = costs[task]
        raw = [(r[-3], r[-2]) if task == "tsp" else (r[-2], r[-1]) for r in records]
        assert len(raw) == 232 and all(0 < m <= min(c) for m, c in raw)
        result = audit(group, raw)
        result["individual"] = [round(audit(group, [r])["gap"], 12) for r in raw]
        if task == "tsp":
            names = sorted({r[0] for r in records})
            result["omit_source"] = {
                name: audit(
                    group,
                    [v for v, r in zip(raw, records, strict=True) if r[0] != name],
                )["gap"]
                for name in names
            }
            seen = set(costs["repeated_rows"])
            result["omit_repeated"] = audit(
                group, [v for i, v in enumerate(raw) if i not in seen]
            )["gap"]
        out[label] = result
    return out
