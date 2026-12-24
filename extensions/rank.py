"""Retain all common settings and compare ranking by mean and threshold share."""

import csv
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from statistics import mean

from decision.analysis import check

ROOT = Path(__file__).resolve().parents[1]
CUTS = (0.8, 0.9, 0.95, 0.99, 1.0)


def grid():
    data = defaultdict(lambda: defaultdict(list))
    for agent in ("sol", "composer"):
        with (ROOT / f"grid/reports/grid-measures-{agent}.csv").open() as f:
            for r in csv.DictReader(f):
                assert r["agent"] == agent and r["infra_failure"] == "False"
                data[r["task"], r["version"]][agent].append(float(r["hidden_ratio"]))
    assert len(data) == 88
    return {k: v for k, v in data.items() if len(v) == 2}


def menu(strict):
    read = lambda name: json.loads((ROOT / name).read_bytes())
    tags = read("external/unconstrained.json")["affected_cases"]
    omit = set(tags["visible"] + tags["hidden"]) if strict else set()
    actions = [
        json.loads(s)
        for s in (ROOT / "decision/actions.jsonl").read_text().splitlines()
    ]
    trials = check(read("decision/cases.json"), actions)
    data = defaultdict(lambda: defaultdict(list))
    for (model, task, i), arms in trials.items():
        if f"{task}{i:02}" not in omit:
            for arm, item in arms.items():
                data[task, arm][model].append(item["grade"])
    return data


def scores(values):
    return [mean(values), *(sum(x >= c for x in values) / len(values) for c in CUTS)]


def direction(a, b):
    return int(a > b) - int(a < b)


def summary(data):
    names = sorted(next(iter(data.values())))
    assert all(
        sorted(v) == names and len({len(x) for x in v.values()}) == 1
        for v in data.values()
    )
    tasks = sorted({task for task, _ in data})

    def aggregate(omit=None):
        return {
            name: scores(
                [x for (task, _), v in data.items() if task != omit for x in v[name]]
            )
            for name in names
        }

    cells = {k: {n: scores(v[n]) for n in names} for k, v in data.items()}

    def compare(groups):
        results = []
        for j in range(1, 6):
            changes = ties = initial_ties = 0
            for v in groups:
                for a, b in combinations(names, 2):
                    before = direction(v[a][0], v[b][0])
                    after = direction(v[a][j], v[b][j])
                    changes += before * after < 0
                    ties += after == 0
                    initial_ties += before == 0
            results.append([changes, ties, initial_ties])
        return results

    return {
        "cells": len(cells),
        "n_per_system": sum(len(v[names[0]]) for v in data.values()),
        "aggregate": aggregate(),
        "overall_changes": compare([aggregate()]),
        "within_cell": compare(cells.values()),
        "omit_task": {t: aggregate(t) for t in tasks},
        "equal_cell": {
            name: [mean(c[name][i] for c in cells.values()) for i in range(6)]
            for name in names
        },
    }


def report():
    return {
        "grid": summary(grid()),
        "menu": summary(menu(False)),
        "excluded": summary(menu(True)),
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
