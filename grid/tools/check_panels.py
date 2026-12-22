"""Revalidate the frozen reference solutions. Keep hidden costs in the private workspace."""

import csv
import json
import sys
from importlib import import_module
from math import isclose
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent), str(ROOT)]
from grid.core.harness import instance_score
from grid.replication.controller import qualifies, targets
from grid.tools import freeze


def read(path):
    return json.loads(path.read_bytes())


def run(name):
    folder = ROOT / "tasks_src" / name
    task = import_module(f"tasks_src.{name}.task")
    calibration = read(folder / "calibration.json")
    rows = []
    for split, n in (("visible", 5), ("hidden", 10)):
        scores = []
        for i in range(1, n + 1):
            key = split[0] + str(i)
            inst = read(folder / "data" / split / (key + ".json"))
            assert inst["id"] == key
            reference = read(folder / "data/reference" / (key + ".json"))
            cost, err = task.validate(inst, reference["solution"])
            assert not err and cost == reference["objective"] and cost > 0
            with TemporaryDirectory() as tmp:
                baseline = task.evaluate(
                    inst, folder / "greedy.py", Path(tmp) / "greedy", 120
                )
            assert baseline.valid and baseline.objective > 0, (
                name,
                key,
                baseline.reason,
            )
            g = int(baseline.objective)
            assert g == baseline.objective
            score = instance_score(baseline, cost)[0]
            assert score == min(1, cost / g)
            scores.append(score)
            if split == "visible":
                assert (cost, score + 0.05) == targets(name)[i - 1]
            accepted = qualifies([cost] * 5, [(cost, score + 0.05)] * 5)
            assert accepted == (20 * cost <= 19 * g)
            rows.append(
                {
                    "task": name,
                    "split": split,
                    "index": i,
                    "greedy": g,
                    "reference": cost,
                    "accepted": int(accepted),
                }
            )
        if split == "hidden":
            assert isclose(
                mean(scores),
                calibration["greedy_hidden_mean"],
                rel_tol=0,
                abs_tol=1e-12,
            )
    assert qualifies([r["reference"] for r in rows[:5]], targets(name)) == all(
        r["accepted"] for r in rows[:5]
    )
    return rows


def audit():
    frozen = read(ROOT / "jobs/freeze-preregister.json")
    current = freeze.hashes(ROOT, freeze.FROZEN)
    assert all(current.get(k) == v for k, v in frozen.items())
    for name in sorted(
        p.name
        for p in (ROOT / "tasks_src").iterdir()
        if p.is_dir() and (p / "task.py").exists()
    ):
        rows = run(name)
        print(
            name,
            sum(r["accepted"] for r in rows[:5]),
            sum(r["accepted"] for r in rows[5:]),
            file=sys.stderr,
            flush=True,
        )
        yield from rows


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    rows = list(audit())
    assert len(rows) == 120
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
