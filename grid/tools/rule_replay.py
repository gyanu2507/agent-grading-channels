"""Release counts up to the original first qualification, without objectives."""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from grid.replication.controller import qualifies, targets
from grid.tools.visible_replay import requests


def prefix(vectors, rules, one_point):
    for position, values in enumerate(vectors, 1):
        original = qualifies(values, rules)
        counts = {"valid": 0, "five": 0, "capped": 0, "one": 0}
        for cost, (ref, threshold), lower in zip(values, rules, one_point, strict=True):
            if cost is None:
                continue
            score = ref / cost
            counts["valid"] += 1
            counts["five"] += score >= threshold
            counts["capped"] += score >= min(1, threshold)
            counts["one"] += score >= lower
        assert original == (counts["five"] == 5)
        yield dict(position=position, **counts)
        if original:
            return


def records():
    for agent, task, attempt, row, vectors in requests():
        path = ROOT / "tasks_src" / task / "calibration.json"
        scores = json.loads(path.read_bytes())["greedy_visible"]
        one = [scores[f"v{i}"] + 0.01 for i in range(1, 6)]
        items = list(prefix(vectors, targets(task), one))
        assert bool(row["offer"]) == bool(items and items[-1]["five"] == 5)
        for counts in items:
            yield dict(agent=agent, task=task, attempt=attempt, **counts)


if __name__ == "__main__":
    rows = list(records())
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
