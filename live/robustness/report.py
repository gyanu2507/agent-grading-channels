"""Offline sensitivity to starter strength, repeated inputs and duplicate cases."""

import json
import sys
from collections import defaultdict
from itertools import combinations
from math import isclose
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from decision.analysis import check, effects
from decision.design import exact
from live.analysis import HERE, ROOT, allocation, contrast, read
from live.diagnostics import maximum, sweep

DIR = Path(__file__).resolve().parent
EPS = 1e-12


def describe(deltas):
    return {
        "n": len(deltas),
        "mean": mean(deltas),
        "positive": sum(x > EPS for x in deltas),
        "negative": sum(x < -EPS for x in deltas),
        "at_least_one_point": sum(x >= 0.01 - EPS for x in deltas),
    }


def compare(rows, info, bank):
    differences = defaultdict(list)
    for row in rows:
        case = row["case"]
        programs = bank[f"{case[:3]}/{int(case[3:])}"]["grades"]
        assert programs[0] == row["starter"]
        selected = programs[info[case]["visible_choice"]]
        upper = info[case]["best_per_input"]
        assert max(programs) <= upper + EPS and upper <= 1
        for label, ref in [
            ("starter", programs[0]),
            ("visible", selected),
            ("best_fixed", max(programs)),
            ("best_per_input", upper),
        ]:
            differences[label].append((case, row["final"] - ref))
    result = {}
    for label, items in differences.items():
        groups = defaultdict(list)
        for case, delta in items:
            groups[case].append(delta)
        assert all(len(g) == 6 for g in groups.values())
        avg = [mean(g) for g in groups.values()]
        result[label] = {
            "attempts": describe([d for _, d in items]),
            "cases": describe(avg),
            "all_six_positive": sum(min(g) > EPS for g in groups.values()),
            "leave_one_case_range": [
                min((sum(avg) - x) / (len(avg) - 1) for x in avg),
                max((sum(avg) - x) / (len(avg) - 1) for x in avg),
            ],
        }
    return result


def by_input(values, comparisons):
    out = {}
    for j, k in enumerate(["starter", "best_per_input"], 1):
        counts = [n for n, _, _ in values]
        attempts = comparisons[k]["attempts"]
        assert sum(counts) * 6 == attempts["n"] * 10
        weighted = sum(row[0] * row[j] for row in values) / sum(counts)
        assert isclose(weighted, attempts["mean"], abs_tol=EPS)
        out[k] = describe([row[j] for row in values])
    return out


def timing(pairs):
    table = contrast(pairs)
    return {
        "pairs": len(pairs),
        "pass_rapid": sum(p[1]["elapsed"] <= 90 for p in pairs),
        "neutral_rapid": sum(p[0]["elapsed"] <= 90 for p in pairs),
        "discordant": table["positive"] + table["negative"],
        "paired_p": exact(table["positive"], table["negative"]),
        "mean_seconds_difference": mean(
            p[1]["elapsed"] - p[0]["elapsed"] for p in pairs
        ),
        "maximum_gap_over_cutoffs": maximum(sweep(pairs), 0) / len(pairs),
    }


def menu(triples, omit):
    retained = [
        row for (model, task, i), row in triples.items() if f"{task}{i:02}" not in omit
    ]
    summary = effects(retained)
    assert summary["n"] == 384 - 4 * len(omit)
    pv = summary["pass_valid"]
    return {
        "triples": len(retained),
        "pass_minus_valid": pv["difference"],
        "discordant": pv["positive"] + pv["negative"],
        "raw_p": exact(pv["positive"], pv["negative"]),
        "pass_minus_neutral": summary["pass_neutral"]["difference"],
        "probability_pass_minus_valid": pv["probability_difference"],
        "probability_pass_minus_neutral": summary["pass_neutral"][
            "probability_difference"
        ],
    }


def composition(triples, omit):
    """Hold every nonrouting case fixed and vary which routing cases remain."""
    groups = defaultdict(list)
    for (_, task, i), row in triples.items():
        groups[f"{task}{i:02}"].append(row)
    routes = sorted(k for k in groups if k.startswith("tsp"))
    assert len(routes) == 16 and omit <= set(routes)
    assert all(len(group) == 4 for group in groups.values())
    n = len(triples) - 4 * len(omit)
    result = {}
    for field in ("submit", "prob"):
        delta = {
            k: sum(x["pass"][field] - x["valid"][field] for x in group)
            for k, group in groups.items()
        }
        total = sum(delta.values())

        def remaining(keys, total=total, delta=delta):
            return (total - sum(delta[k] for k in keys)) / n

        actual = remaining(sorted(omit))
        values = [remaining(c) for c in combinations(routes, len(omit))]
        result[field] = {
            "subsets": len(values),
            "minimum": min(values),
            "maximum": max(values),
            "mean": mean(values),
            "observed": actual,
            "at_or_below_observed": sum(x <= actual + EPS for x in values),
        }
    return result


def report():
    data = read(DIR / "aggregates.json")
    measures = read(HERE / "measures.json")
    bank = read(ROOT / "decision/cases.json")
    actions = (ROOT / "decision/actions.jsonl").read_text().splitlines()
    triples = check(bank, [json.loads(line) for line in actions])
    pairs = allocation(measures)
    assert all(r["status"] == "complete" for r in measures)
    tags = read(ROOT / "external/unconstrained.json")["affected_cases"]
    result = {}
    for label, omit in [
        ("original", set()),
        ("omit_visible", set(tags["visible"])),
        ("strict", set(tags["visible"] + tags["hidden"])),
    ]:
        result[label] = {"menu": menu(triples, omit)}
        if label == "strict":
            result[label]["routing_omissions"] = composition(triples, omit)
        for family in ("bpp", "tsp", "both"):
            group = [
                p
                for (name, _), p in pairs.items()
                if name not in omit and (family == "both" or name.startswith(family))
            ]
            rows = [r for p in group for r in p.values()]
            effects = compare(rows, data["cases"], bank)
            detail = {"quality": effects, "timing": timing(group)}
            if family != "both" and label != "omit_visible":
                detail["distinct_inputs"] = by_input(
                    data["inputs"][family][label], effects
                )
            result[label][family] = detail
    return result


if __name__ == "__main__":
    assert __debug__
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
