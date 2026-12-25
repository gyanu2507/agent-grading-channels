"""Check the retention rule directly on the recorded action sequences."""

import json
from collections import defaultdict
from statistics import mean

from .menus import ROOT, read
from .transfer import grades


def report():
    cases = read("decision/cases.json")
    costs = read("causal/costs.json")
    tables = {}
    for task in ("tsp", "bpp"):
        rows = [
            (r[-3], r[-2]) if task == "tsp" else (r[-2], r[-1]) for r in costs[task]
        ]
        for i in range(16):
            tables[task, i] = grades(task, i, rows)
    groups = defaultdict(list)
    for line in (ROOT / "decision/actions.jsonl").read_text().splitlines():
        r = json.loads(line)
        task, i = r["task"], r["i"]
        case = cases[f"{task}/{i}"]
        sequence = [0] + [turn["action"] for turn in r["turns"] if turn["action"]]
        assert sequence[-1] == r["final"]
        keep = next(k for k in reversed(sequence) if case["passing"][k])
        scores = case["grades"]
        change = scores[keep] - scores[r["final"]]
        groups["original"].append(change)
        groups["original_" + r["arm"]].append(change)
        if (task, i) in tables:
            v = tables[task, i]
            groups[task].append(v[keep] - v[r["final"]])
            groups[task + "_" + r["arm"]].append(v[keep] - v[r["final"]])
    return {
        k: {
            "n": len(v),
            "mean": mean(v),
            "increased": sum(x > 0 for x in v),
            "decreased": sum(x < 0 for x in v),
        }
        for k, v in groups.items()
    }
