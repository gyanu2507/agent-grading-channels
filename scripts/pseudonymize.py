#!/usr/bin/env python3
"""Replace real task names with stable pseudonyms.

usage: pseudonymize.py IN.csv OUT.csv [--format A] [--drop col ...]

The key lives in data/private/task_key.csv (real name -> label like A-07) and
is the only file that holds real task names. New names get the next free label
for their format. Free-text columns are scrubbed of any known task name, and
path-like columns are dropped by default.
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY = ROOT / "data" / "private" / "task_key.csv"
NAME_COLS = ("task", "parent_task")
DEFAULT_DROP = {"path", "source_path", "source_file", "trial_id"}


def load_key() -> dict[str, str]:
    if not KEY.exists():
        return {}
    with KEY.open() as f:
        return {r["task"]: r["label"] for r in csv.DictReader(f)}


def save_key(key: dict[str, str]) -> None:
    with KEY.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["task", "label"])
        for task, label in sorted(key.items(), key=lambda kv: kv[1]):
            w.writerow([task, label])


def label_for(key: dict[str, str], task: str, fmt: str) -> str:
    if task not in key:
        used = [int(l.split("-")[1]) for l in key.values() if l.startswith(fmt + "-")]
        key[task] = f"{fmt}-{(max(used) + 1) if used else 1:02d}"
    return key[task]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--format", default=None, help="format letter when the file has no format column")
    ap.add_argument("--drop", nargs="*", default=[])
    a = ap.parse_args()

    key = load_key()
    with open(a.src) as f:
        rows = list(csv.DictReader(f))
    drop = DEFAULT_DROP | set(a.drop)
    for r in rows:
        fmt = r.get("format") or a.format or "T"
        for col in NAME_COLS:
            if r.get(col):
                r[col] = label_for(key, r[col], fmt[0])
    # Longest names first so a name that contains another is replaced whole.
    names = sorted(key, key=len, reverse=True)
    pat = re.compile("|".join(re.escape(n) for n in names)) if names else None
    out = []
    for r in rows:
        clean = {k: v for k, v in r.items() if k not in drop}
        if "agent" in clean:
            ag = clean["agent"].lower()
            clean["agent"] = "codex" if "codex" in ag else "claude-code" if "claude" in ag else (
                "oracle" if "oracle" in ag else "nop" if "nop" in ag else "json-terminal-agent")
        if pat:
            for k, v in clean.items():
                if k not in NAME_COLS and isinstance(v, str):
                    clean[k] = pat.sub(lambda m: key[m.group(0)], v)
        out.append(clean)
    Path(a.dst).parent.mkdir(parents=True, exist_ok=True)
    with open(a.dst, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    save_key(key)
    print(f"{len(out)} rows -> {a.dst}; key holds {len(key)} tasks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
