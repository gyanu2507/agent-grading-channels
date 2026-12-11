#!/usr/bin/env python3
"""Print one run's agent steps for hand-checking, with secrets redacted.

usage: show_step.py TRIAL_ID [FROM_STEP] [TO_STEP]

Looks the trial up in data/private/trajectories.csv. Redacts anything that
looks like an API key or token before printing, and truncates long output.
For reading on screen only. Don't paste the output anywhere public.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRET = re.compile(
    r"(?:sk-[A-Za-z0-9_\-]{12,}|sk-ant-[A-Za-z0-9_\-]{12,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
    r"xox[abp]-[A-Za-z0-9\-]{10,}|AIza[0-9A-Za-z_\-]{30,}|"
    r"(?i:(?:api[_-]?key|token|secret|password)\s*[=:]\s*)\S{8,})"
)


def main() -> int:
    tid = sys.argv[1]
    lo = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    hi = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
    with (ROOT / "data" / "private" / "trajectories.csv").open() as f:
        row = next((r for r in csv.DictReader(f) if r["trial_id"] == tid), None)
    if row is None:
        print("unknown trial id")
        return 1
    t = json.loads((Path(row["path"]) / "agent" / "trajectory.json").read_text())
    steps = [s for s in t.get("steps") or [] if s.get("source") == "agent"]
    for i, s in enumerate(steps):
        if not lo <= i <= hi:
            continue
        acts = [tc.get("arguments") for tc in s.get("tool_calls") or []]
        obs = s.get("observation") or {}
        out = "\n".join(str(r.get("content", "")) for r in (obs.get("results") or [])) if isinstance(obs, dict) else str(obs)
        print(f"===== step {i} =====")
        print(SECRET.sub("[REDACTED]", (s.get("message") or "")[:1500]))
        print("--- action ---")
        print(SECRET.sub("[REDACTED]", json.dumps(acts)[:3000]))
        print("--- output ---")
        print(SECRET.sub("[REDACTED]", out[:3000]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
