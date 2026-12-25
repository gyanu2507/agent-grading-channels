"""Effects of a second banner with the first signal held at ALL PASS."""

from collections import defaultdict
from statistics import mean

from .menus import MODELS, distribution, read, states


def stage(case, table, base="valid"):
    grades = case["grades"]
    reach = stop = edit = 0
    for k, p in table["pass", 0][2].items():
        if not k or not case["passing"][k]:
            continue
        reach += p
        v, b = (table[arm, k][2] for arm in (base, "pass"))

        def edit_value(policy):
            return sum(prob * grades[j] for j, prob in policy.items() if j) / (
                1 - policy[0]
            )

        ev, eb = edit_value(v), edit_value(b)
        stop += p * (b[0] - v[0]) * (grades[k] - (ev + eb) / 2)
        edit += p * (1 - (v[0] + b[0]) / 2) * (eb - ev)
    once = distribution(table, ("pass", base), grades)[0]
    twice = distribution(table, ("pass", "pass"), grades)[0]
    delta = twice["grade"] - once["grade"]
    assert abs(delta - stop - edit) < 1e-12
    return {
        "reach": reach,
        "stop": stop,
        "edit": edit,
        "grade": delta,
        "voluntary": twice["voluntary"] - once["voluntary"],
    }


def report():
    groups = defaultdict(list)
    tags = read("external/unconstrained.json")["affected_cases"]
    omit = set(tags["visible"] + tags["hidden"])
    for (model, t, i), _, case, table, _ in states():
        d = stage(case, table)
        neutral = stage(case, table, "neutral")
        d.update({"vs_neutral_" + k: v for k, v in neutral.items()})
        labels = ["all", t]
        if t in ("bpp", "tsp"):
            labels += ["external", t + "_" + model, "external_" + model]
            if f"{t}{i:02d}" not in omit:
                labels += ["external_clean"]
        else:
            labels += ["internal"]
        for key in labels:
            groups[key].append((model, (t, i), d))
    out = {}
    for k, g in groups.items():
        cases = sorted({v for _, v, _ in g})
        summary = {field: mean(r[field] for _, _, r in g) for field in g[0][2]}
        case_effects = [mean(r["grade"] for _, key, r in g if key == c) for c in cases]
        summary["cases"] = len(cases)
        summary["decrease"] = sum(v < -1e-12 for v in case_effects)
        summary["increase"] = sum(v > 1e-12 for v in case_effects)

        def limits(vals):
            return [min(vals), max(vals)]

        summary["omit_case"] = limits(
            [mean(case_effects[:i] + case_effects[i + 1 :]) for i in range(len(cases))]
        )
        if len({m for m, _, _ in g}) > 1:
            summary["omit_model"] = limits(
                [mean(r["grade"] for mid, _, r in g if mid != m) for m in MODELS]
            )
        summary["neutral_omit_case"] = limits(
            [mean(r["vs_neutral_grade"] for _, key, r in g if key != c) for c in cases]
        )
        if len({m for m, _, _ in g}) > 1:
            summary["neutral_omit_model"] = limits(
                [
                    mean(r["vs_neutral_grade"] for mid, _, r in g if mid != m)
                    for m in MODELS
                ]
            )
        out[k] = summary
    return out
