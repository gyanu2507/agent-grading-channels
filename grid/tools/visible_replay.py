"""Replay logged requests under a diagnostic ceiling on the eligibility threshold."""

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from grid.replication.controller import qualifies, targets


def replay(vectors, rules):
    capped = [(ref, min(1.0, threshold)) for ref, threshold in rules]
    hard = [k for k, (_, threshold) in enumerate(rules) if threshold > 1]
    met = sum(
        any(v[k] is not None and rules[k][0] / v[k] >= rules[k][1] for v in vectors)
        for k in hard
    )
    return {
        "active": len(vectors),
        "above_reference": len(hard),
        "above_met": met,
        "original": int(any(qualifies(v, rules) for v in vectors)),
        "capped": int(any(qualifies(v, capped) for v in vectors)),
    }


def requests():
    with (ROOT / "replication/measures.csv").open() as stream:
        rows = {
            (r["agent"], r["task"], int(r["attempt"])): r
            for r in csv.DictReader(stream)
        }
    assert len(rows) == 192
    for agent in ("sol", "composer"):
        folder = ROOT / "jobs" / ("signal-" + agent)
        logs = defaultdict(list)
        for line in folder.with_suffix(".jsonl").read_text().splitlines():
            event = json.loads(line)
            logs[event["trial"]].append(event)
        files = [
            (p.parent, json.loads(p.read_bytes())) for p in folder.glob("*/result.json")
        ]
        seq = Counter()
        for path, trial in sorted(
            files, key=lambda item: (item[1]["started_at"], item[0].name)
        ):
            task = trial["task_name"].split("-")[0]
            seq[task] += 1
            row = rows.pop((agent, task, seq[task]))
            start, end = [
                datetime.fromisoformat(trial["agent_execution"][k]).timestamp()
                for k in ("started_at", "finished_at")
            ]
            events = logs.pop(path.name, [])
            assert sum(e["when"] >= start for e in events) == int(row["checks"])
            vectors = [e["objectives"] for e in events if start <= e["when"] <= end]
            yield agent, task, seq[task], row, vectors
        assert not logs
    assert not rows


def records():
    for agent, task, attempt, row, vectors in requests():
        flags = replay(vectors, targets(task))
        assert flags["original"] == bool(row["offer"])
        assert flags["capped"] >= flags["original"]
        yield dict(agent=agent, task=task, attempt=attempt, **flags)


if __name__ == "__main__":
    data = list(records())
    writer = csv.DictWriter(sys.stdout, fieldnames=list(data[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
