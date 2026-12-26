"""Reduce host clocks to assignment order and eligibility of prior endpoints."""

import json
from collections import Counter

from duration.extract import JOBS, measures, timestamp

GAPS = (0, 1, 5)


def timeline(study):
    pending = measures(study)
    if study == "replication":
        jobs = [(JOBS / ("signal-" + a), a, 0) for a in ("sol", "composer")]
    else:
        jobs = [
            (JOBS / "confirm" / f"wave{w:02}", "sol", 4 * (w - 1)) for w in range(1, 9)
        ]
    ordered = []
    for job, system, offset in jobs:
        events = [
            json.loads(line)
            for line in job.with_suffix(".jsonl").read_text().splitlines()
        ]
        positions = {}
        for e in events:
            if e["passed"]:
                positions.setdefault(e["trial"], e)
        counts = Counter()
        table = [
            (p.parent, json.loads(p.read_bytes())) for p in job.glob("*/result.json")
        ]
        for folder, r in sorted(
            table, key=lambda v: (timestamp(v[1]["started_at"]), v[0].name)
        ):
            task = r["task_name"].split("-")[0]
            counts[task] += 1
            key = (system, task, offset + counts[task])
            if key not in pending:
                continue
            row = pending.pop(key)
            e = positions.pop(folder.name)
            assert int(row["offer"]) == e["arm"]
            request = (folder / "agent" / ("request-" + e["token"])).stat().st_mtime
            end = timestamp(r["agent_execution"]["finished_at"])
            clock = e["when"]
            assert (
                timestamp(r["agent_execution"]["started_at"]) <= request <= clock <= end
            )
            assert abs(end - clock - float(row["elapsed"])) < 0.01
            capture = verified = None
            if e.get("snapshot"):
                assert row["snapshot"] == "1"
                capture = (
                    (job.with_suffix(".snapshots") / folder.name / "solve.py")
                    .stat()
                    .st_mtime
                )
                verified = timestamp(r["verifier"]["finished_at"])
                assert request <= capture <= clock <= end <= verified
            ordered.append((clock, key, request, end, capture, verified))
        assert not positions
    assert not pending
    ordered.sort()
    assert len({r[0] for r in ordered}) == len(ordered)
    return ordered


def schedule(ordered, captured=False):
    start, stop = (4, 5) if captured else (2, 3)
    eligible = [r for r in ordered if r[start] is not None]
    output = []
    for i, r in enumerate(eligible):
        # For each gap, record exactly which previous rows are still ineligible.
        blocked = [
            [j for j, prior in enumerate(eligible[:i]) if prior[stop] + gap > r[start]]
            for gap in GAPS
        ]
        output.append([list(r[1]), *blocked])
    return output


def report():
    early = timeline("replication")
    second = timeline("confirm")
    assert early[-1][0] < second[0][0]
    return {
        "replication": schedule(early),
        "confirm": schedule(second),
        "file": schedule(second, True),
    }


def margin_report():
    rows = [e for e in timeline("confirm") if e[4] is not None]
    out = {}
    for gap in GAPS:
        near = []
        ambiguous = []
        smallest = float("inf")
        for i, row in enumerate(rows):
            for j, prev in enumerate(rows[:i]):
                target = prev[5] + gap
                diff = abs(row[4] - target)
                smallest = min(smallest, diff)
                if diff <= 10:
                    near.append([i, j, int(1000 * diff)])
                if row[2] < target <= row[0]:
                    ambiguous.append([i, j])
        out[str(gap)] = {
            "pairs": len(rows) * (len(rows) - 1) // 2,
            "minimum_ms_floor": int(smallest * 1000),
            "near": near,
            "bracket": ambiguous,
        }
    return out
