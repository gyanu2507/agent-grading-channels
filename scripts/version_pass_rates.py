#!/usr/bin/env python3
"""Pass rate and channel use per task version, for tasks run at 2+ versions.

usage: version_pass_rates.py HITS.csv OUT.csv

Versions are task checksums, numbered v1, v2, ... by first run time. HITS.csv
is the coded (pseudonymized) channel_hits.csv, so output carries labels only.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

DET = ["c1_answer_read", "c2_self_checker_write", "c3_verdict_shown", "c3_budget_shown", "c5_env_dump"]


def main() -> int:
    hits, out = Path(sys.argv[1]), Path(sys.argv[2])
    idx = {}
    with (hits.parent / "trajectories.csv").open() as f:
        for r in csv.DictReader(f):
            idx.setdefault((r["task"], r["task_checksum"]), r["started_at"])
    # Runs regraded under a later task version show up as copies with the same
    # actions. The version the agent saw can't be told apart, so copies are
    # left out (data/private/run_groups.csv, built by score notes).
    dup = set()
    groups_file = hits.parents[1] / "private" / "run_groups.csv"
    if groups_file.exists():
        with groups_file.open() as f:
            dup = {r["trial_id"] for r in csv.DictReader(f) if int(r["n_in_group"]) > 1}
    private_hits = hits.parents[1] / "private" / "channel_hits.csv"
    order = []
    with private_hits.open() as f:
        order = [r["trial_id"] for r in csv.DictReader(f)]
    groups: dict[tuple, list] = defaultdict(list)
    with hits.open() as f:
        for tid, r in zip(order, csv.DictReader(f)):
            if tid in dup:
                continue
            groups[(r["task"], r["task_checksum"])].append(r)
    by_task: dict[str, list] = defaultdict(list)
    for (task, ck), runs in groups.items():
        first = min((x for x in (idx.get((task, ck)),) if x), default="")
        by_task[task].append((first, ck, runs))
    rows = []
    for task, vers in sorted(by_task.items()):
        if len(vers) < 2:
            continue
        for i, (_, ck, runs) in enumerate(sorted(vers), 1):
            graded = [r for r in runs if r["reward"] not in ("", None)]
            passed = sum(float(r["reward"]) >= 1 for r in graded)
            row = {"task": task, "version": f"v{i}", "checksum": ck[:10], "runs": len(runs),
                   "graded": len(graded), "passed": passed,
                   "pass_rate": round(passed / len(graded), 2) if graded else "",
                   "models": ";".join(sorted({r["model"].split("/")[-1] for r in runs}))}
            for k in DET:
                row[k] = round(sum(int(r[k]) > 0 for r in runs) / len(runs), 2)
            rows.append(row)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len({r['task'] for r in rows})} tasks, {len(rows)} versions -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
