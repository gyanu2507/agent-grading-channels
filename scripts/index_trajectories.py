#!/usr/bin/env python3
"""Index Harbor trial results into one CSV row per run.

usage: index_trajectories.py OUT.csv ROOT [ROOT ...]

Finds every result.json under the roots, dedupes copies by the trial id, and
records task, version (task_checksum), model, effort, reward, tokens, steps and
timing. Reads trajectory.json only for step counts and token totals. Never
copies message text, so no secrets reach the output.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path


def ts(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def row_for(result_path: Path) -> dict | None:
    try:
        r = json.loads(result_path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(r, dict) or "task_name" not in r:
        return None
    trial_dir = result_path.parent
    traj = trial_dir / "agent" / "trajectory.json"
    agent_cfg = ((r.get("config") or {}).get("agent") or {})
    kwargs = agent_cfg.get("kwargs") or {}
    rewards = ((r.get("verifier_result") or {}).get("rewards") or {})
    reward = rewards.get("reward")
    start, end = ts(r.get("started_at")), ts(r.get("finished_at"))
    exc = r.get("exception_info") or {}
    task = (r.get("task_name") or "").split("/")[-1]
    agent_name = (agent_cfg.get("name") or "").lower()
    parts = trial_dir.parts
    if re.match(r"^NC-\d+", task, re.I):
        # Negative control: a deliberately broken solution run as the oracle.
        # Reward 0 is the right answer. The parent task is in the path.
        role, control = "negative_control", task
        anchor = next((i for i, p in enumerate(parts) if p in {"authoring", "tasks"}), None)
        task = parts[anchor + 1] if anchor is not None and anchor + 1 < len(parts) else task
    elif "oracle" in agent_name:
        role, control = "oracle", ""
    elif "nop" in agent_name:
        role, control = "nop", ""
    else:
        role, control = "agent", ""
    row = {
        "trial_id": r.get("id"),
        "role": role,
        "control": control,
        "task": task,
        "task_checksum": r.get("task_checksum"),
        "model": agent_cfg.get("model_name") or (r.get("agent_info") or {}).get("model_name"),
        "effort": kwargs.get("reasoning_effort") or kwargs.get("effort") or "",
        "agent": agent_cfg.get("name"),
        "reward": reward,
        "n_rewards": len(rewards),
        "exception": exc.get("exception_type", "") if isinstance(exc, dict) else str(exc)[:40],
        "started_at": r.get("started_at"),
        "wall_sec": round((end - start).total_seconds()) if start and end else "",
        "steps": "",
        "prompt_tokens": "",
        "completion_tokens": "",
        "cost_usd": "",
        "has_traj": traj.exists(),
        "has_rubric": (trial_dir / "rubric_score.txt").exists(),
        "path": str(trial_dir),
    }
    if traj.exists():
        try:
            t = json.loads(traj.read_text())
            fm = t.get("final_metrics") or {}
            row.update(
                steps=len(t.get("steps") or []),
                prompt_tokens=fm.get("total_prompt_tokens", ""),
                completion_tokens=fm.get("total_completion_tokens", ""),
                cost_usd=round(fm["total_cost_usd"], 4) if fm.get("total_cost_usd") is not None else "",
            )
        except (OSError, ValueError):
            pass
    return row


def main() -> int:
    out, roots = Path(sys.argv[1]), [Path(p).expanduser() for p in sys.argv[2:]]
    seen: dict[str, dict] = {}
    copies = 0
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in {"node_modules", ".git", ".venv"}]
            if "result.json" in filenames:
                row = row_for(Path(dirpath) / "result.json")
                if row is None or not row["trial_id"]:
                    continue
                prev = seen.get(row["trial_id"])
                if prev is None or (row["has_traj"] and not prev["has_traj"]):
                    seen[row["trial_id"]] = row
                copies += prev is not None
    rows = sorted(seen.values(), key=lambda r: (r["task"], r["started_at"] or ""))
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} unique trials ({copies} duplicate copies skipped) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
