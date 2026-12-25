"""Separate the chance of stopping from the distribution of edits conditional on continuing."""

from itertools import permutations, product
from statistics import mean

from .menus import distribution, read, states

LEAVES = ("initial_stop", "initial_edit", "later_stop", "later_edit")


def hybrid(table, grades, arms):
    policy = {}
    for current in range(4):
        i = 2 if current else 0
        stop = table[arms[i], current][2][0]
        menu = table[arms[i + 1], current][2]
        total = sum(p for action, p in menu.items() if action)
        p = {
            action: ((1 - stop) * v / total if action else stop)
            for action, v in menu.items()
        }
        policy[0, current] = (None, None, p)
    return distribution(policy, (0, 0), grades)[0]


def decompose(table, grades, base):
    results = {s: hybrid(table, grades, s) for s in product([base, "pass"], repeat=4)}
    out = {}
    for key in ("grade", "voluntary", "worse"):
        terms = {k: [] for k in LEAVES}
        for perm in permutations(range(4)):
            arms = [base] * 4
            value = results[tuple(arms)][key]
            for i in perm:
                arms[i] = "pass"
                after = results[tuple(arms)][key]
                terms[LEAVES[i]].append(after - value)
                value = after
        out[key] = {k: mean(v) for k, v in terms.items()}
        out[key]["total"] = results[("pass",) * 4][key] - results[(base,) * 4][key]
        assert abs(sum(out[key][k] for k in LEAVES) - out[key]["total"]) < 1e-12
        for kind, indices in [("stop_only", [0, 2]), ("edit_only", [1, 3])]:
            arms = tuple("pass" if i in indices else base for i in range(4))
            out[key][kind] = results[arms][key] - results[(base,) * 4][key]
    return out


def report():
    d = []
    tags = read("external/unconstrained.json")["affected_cases"]
    omit = set(tags["visible"] + tags["hidden"])
    for (model, task, i), _, case, table, _ in states():
        group = ["all", model, task]
        clean = f"{task}{i:02d}" not in omit
        if clean:
            group.append("strict")
        if task in ("bpp", "tsp"):
            group.append("external")
            if clean:
                group.append("external_clean")
        else:
            group.append("internal")
        d.append(
            (
                group,
                {b: decompose(table, case["grades"], b) for b in ("valid", "neutral")},
            )
        )
    out = {}
    for label in sorted({g for groups, _ in d for g in groups}):
        rows = [r for groups, r in d if label in groups]
        out[label] = {
            a: {
                k: {name: mean(r[a][k][name] for r in rows) for name in stats}
                for k, stats in results.items()
            }
            for a, results in rows[0].items()
        }
    return out
