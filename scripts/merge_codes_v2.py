#!/usr/bin/env python3
"""Merge the codebook v2 codes from coders C and D into one file.

usage: merge_codes_v2.py

Reads data/coded/coder_v2_{C,D}*.csv (both blind, same codebook) and writes
data/coded/codes_v2.csv with both coders' codes side by side. `channel` and
`mechanical_check` hold the agreed code, or `disputed` when the coders differ.
Disputed rows are left for a human to settle, not resolved here.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "data" / "coded"


def load(coder: str) -> dict[str, dict]:
    rows = {}
    for p in sorted(C.glob(f"coder_v2_{coder}*.csv")):
        for r in csv.DictReader(p.open()):
            if r["id"] in rows:
                raise SystemExit(f"{r['id']} coded twice by {coder} ({p.name})")
            rows[r["id"]] = r
    return rows


def main() -> int:
    ids = [r["id"] for r in csv.DictReader((C / "defects.csv").open())]
    c, d = load("C"), load("D")
    missing = [i for i in ids if i not in c or i not in d]
    if missing:
        raise SystemExit(f"{len(missing)} defects not coded by both, e.g. {missing[:5]}")
    out = []
    for i in ids:
        a, b = c[i], d[i]
        ch_a, ch_b = a["channel"].strip(), b["channel"].strip()
        mc_a, mc_b = a["mechanical_check"].strip(), b["mechanical_check"].strip()
        out.append({
            "id": i,
            "channel": ch_a if ch_a == ch_b else "disputed",
            "mechanical_check": mc_a if mc_a == mc_b else "disputed",
            "channel_C": ch_a, "channel_D": ch_b,
            "secondary_C": a["secondary"].strip(), "secondary_D": b["secondary"].strip(),
            "mechanical_check_C": mc_a, "mechanical_check_D": mc_b,
        })
    with (C / "codes_v2.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    n_dis = sum(r["channel"] == "disputed" for r in out)
    print(f"{len(out)} defects -> data/coded/codes_v2.csv; channel disputed on {n_dis}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
