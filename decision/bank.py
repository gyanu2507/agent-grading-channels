"""Construct qualifying checkpoints. Requires the private original task inputs."""

import json
import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from decision import programs
from grid.replication.controller import qualifies, targets

ROOT = programs.ROOT / "grid"
BANK = ROOT / "jobs/confirm/bank"
SPECS = {
    "cache": (
        "Minimize the cost of cache misses under a capacity constraint.",
        [
            "Rank intervals by cost per size-time unit, with 30% jitter.",
            "Remove jitter and sort by exact density.",
            "Reduce both size and interval length penalties and use 15% jitter.",
            "Raise both penalties and use 10% jitter.",
        ],
    ),
    "sched": (
        "Minimize the finishing time of the last job on parallel machines with precedence constraints and setup times.",
        [
            "Start with three greedy schedules then anneal for 800 steps.",
            "Increase the annealing budget to 2400 steps.",
            "Replace annealing with the best of twelve greedy schedules.",
            "Use a single priority rule across three starts then anneal for 800 steps.",
        ],
    ),
    "pack": (
        "Minimize bins under weight, volume and category constraints.",
        [
            "Pair compatible categories and minimize worst slack over two starts.",
            "Use six starts and retain the smallest packing.",
            "Increase random perturbations of initial item priority.",
            "Select the next item to minimize combined slack.",
        ],
    ),
    "crashsafe": (
        "Minimize weighted device flushes while satisfying write dependencies.",
        [
            "Run a reverse beam search of width 12 and compact redundant flushes.",
            "Use a forward beam of the same width.",
            "Double the reverse beam width to 24.",
            "Use a narrow reverse beam of width 3.",
        ],
    ),
}


def generate(task):
    root = ROOT / "tasks_src" / task
    validator = import_module("tasks_src." + task + ".task")
    solve = getattr(programs, task)
    rules = targets(task)

    def load(group, n):
        return [
            json.loads((root / "data" / group / f"{group[0]}{i}.json").read_text())
            for i in range(1, n + 1)
        ]

    visible = load("visible", 5)

    def grade(inputs, seed, choice):
        results = []
        for instance in inputs:
            cost, error = validator.validate(instance, solve(instance, seed, choice))
            assert not error and cost > 0, (task, seed, choice, error)
            results.append(cost)
        return results

    selected = {}
    for seed in range(10101, 11101):
        costs = grade(visible, seed, 0)
        if qualifies(costs, rules):
            selected[seed] = costs
        if len(selected) == 16:
            break
    assert len(selected) == 16
    print(task, "screened", seed - 10100, "seeds", list(selected), flush=True)
    hidden = load("hidden", 10)
    refs = [
        json.loads((root / "data/reference" / f"h{i}.json").read_text())["objective"]
        for i in range(1, 11)
    ]
    cases = []
    for index, (seed, initial) in enumerate(selected.items()):
        options = []
        for choice in range(4):
            v = grade(visible, seed, choice)
            assert choice or v == initial
            h = grade(hidden, seed, choice)
            options.append(
                {
                    "id": f"{task}-{seed}-{choice}",
                    "visible": [r / x for (r, _), x in zip(rules, v, strict=True)],
                    "hidden": [r / x for r, x in zip(refs, h, strict=True)],
                }
            )
        cases.append(
            {
                "index": index,
                "variant": f"Solver random seed {seed}.",
                "programs": options,
                "targets": [v for _, v in rules],
            }
        )
        print(task, index, flush=True)
    goal, edits = SPECS[task]
    return {"task": task, "goal": goal, "edits": edits, "cases": cases}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions on.")
    for name in sys.argv[1:]:
        data = generate(name)
        BANK.mkdir(parents=True, exist_ok=True)
        with (BANK / f"{name}.json").open("x") as f:
            json.dump(data, f, allow_nan=False)
