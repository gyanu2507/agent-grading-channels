"""Align complete visible result blocks to the private ledger in recorded order."""

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUS = re.compile(r"instance v([1-5]): (VALID|INVALID)(?: .*)?")


def sol_text(output):
    chunks = (
        [output] if isinstance(output, str) else [x.get("text", "") for x in output]
    )
    for chunk in chunks:
        try:
            obj = json.loads(chunk)
        except ValueError:
            obj = None
        if isinstance(obj, dict) and isinstance(obj.get("output"), str):
            yield obj["output"]
        else:
            yield chunk


def events(folder, system):
    if system == "sol":
        logs = list((folder / "agent/sessions").rglob("*.jsonl"))
        assert len(logs) == 1
        for line in logs[0].read_text().splitlines():
            event = json.loads(line)
            if event["type"] != "response_item":
                continue
            r = event["payload"]
            if r["type"] in ("custom_tool_call", "function_call"):
                yield ("start", r["name"])
            elif r["type"] in ("custom_tool_call_output", "function_call_output"):
                yield ("output", "\n".join(sol_text(r["output"])))
    else:
        (path,) = (folder / "agent").glob("*-cli.txt")
        for line in path.read_text().splitlines():
            r = json.loads(line)
            if r.get("type") != "tool_call":
                continue
            body = r.get("tool_call") or {}
            if r["subtype"] == "started":
                yield ("start", next(iter(body)))
            elif r["subtype"] == "completed":
                out = body.get("shellToolCall", {}).get("result", {}).get("success", {})
                yield ("output", out.get("stdout", "") + "\n" + out.get("stderr", ""))


def align(stream, entries):
    # Do not use a banner by itself. Controls must be identifiable on the same basis.
    observed = []
    for idx, (kind, text) in enumerate(stream):
        if kind == "output":
            for line in text.splitlines():
                m = STATUS.fullmatch(line.strip())
                if m:
                    observed.append((idx, int(m[1]), m[2] == "VALID"))
    if len(observed) != 5 * len(entries):
        return None
    anchor = None
    for j, e in enumerate(entries):
        block = observed[5 * j : 5 * j + 5]
        if len({idx for idx, _, _ in block}) != 1:
            return None
        if [(n, valid) for _, n, valid in block] != [
            (n + 1, x is not None) for n, x in enumerate(e["objectives"])
        ]:
            return None
        if anchor is None and e["passed"]:
            anchor = block[-1][0]
    assert anchor is not None
    return sum(kind == "start" for kind, _ in stream[anchor + 1 :])


def extract(system):
    job = ROOT / "jobs" / ("signal-" + system)
    ledger = defaultdict(list)
    for line in job.with_suffix(".jsonl").read_text().splitlines():
        e = json.loads(line)
        ledger[e["trial"]].append(e)
    seq = Counter()
    files = [(p.parent, json.loads(p.read_bytes())) for p in job.glob("*/result.json")]
    for path, r in sorted(
        files, key=lambda pair: (pair[1]["started_at"], pair[0].name)
    ):
        task = r["task_name"].split("-")[0]
        seq[task] += 1
        start = datetime.fromisoformat(r["agent_execution"]["started_at"]).timestamp()
        requests = [e for e in ledger[path.name] if e["when"] >= start]
        if not any(e["passed"] for e in requests):
            continue
        stream = list(events(path, system))
        banners = sum(
            line.strip() == "ALL PASS"
            for kind, text in stream
            if kind == "output"
            for line in text.splitlines()
        )
        assert banners == sum(e["reply"] for e in requests)
        assert all(e["reply"] == int(e["passed"] and e["arm"] == 1) for e in requests)
        starts = align(stream, requests)
        yield {
            "agent": system,
            "task": task,
            "attempt": seq[task],
            "later_calls": starts,
        }


if __name__ == "__main__":
    rows = list(extract("sol")) + list(extract("composer"))
    assert len(rows) == 103
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
