#!/usr/bin/env python3
"""Draw the 40-row human audit sample from the cross-family codes.

usage: make_human_audit.py [--seed N]

Pools (disjoint):
  split     rows with no two-of-three family majority (Claude counted once,
            via the C/D agreed code). All of them go in.
  boundary  rows with a majority, where at least one family said X and
            another named a channel (C1 to C6).
  unanimous everything else, the base-rate slice.

Writes:
  coding/human_audit.csv        blind sheet. No defect ids, no model codes.
  data/private/audit_key.csv    audit_id -> defect id, pool, weight.

Weights are pool size / rows drawn, so per-pool results can be scaled back to
all 579 defects.
"""
from __future__ import annotations

import argparse
import csv
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C, P = ROOT / "data" / "coded", ROOT / "data" / "private"
CHANNELS = {"C1", "C2", "C3", "C4", "C5", "C6"}
SIZE, BOUNDARY = 40, 11
SHOWN = ["format", "scope", "description", "found_by", "when", "note"]
BLANK = ["channel", "secondary", "mechanical_check", "coder_note"]


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def family(pattern):
    return {r["id"]: r["channel"].strip() for p in sorted(C.glob(pattern)) for r in read(p)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261209)
    seed = ap.parse_args().seed
    defects = {r["id"]: r for r in read(C / "defects.csv")}
    claude = {r["id"]: r["channel"].strip() for r in read(C / "codes_v2.csv")}
    gpt, grok = family("coder_gpt_part*.csv"), family("coder_grok_part*.csv")

    pools = {"split": [], "boundary": [], "unanimous": []}
    for i in sorted(defects):
        votes = [v for v in (claude[i], gpt[i], grok[i]) if v != "disputed"]
        top = Counter(votes).most_common(2)
        has_majority = top[0][1] >= 2 and (len(top) == 1 or top[0][1] > top[1][1])
        if not has_majority:
            pools["split"].append(i)
        elif "X" in votes and CHANNELS & set(votes):
            pools["boundary"].append(i)
        elif len(set(votes)) == 1:
            pools["unanimous"].append(i)
        else:
            # majority, no X/channel split (for example C1 vs C5): treat as boundary
            pools["boundary"].append(i)

    rng = random.Random(seed)
    take = {"split": len(pools["split"]), "boundary": BOUNDARY}
    take["unanimous"] = SIZE - take["split"] - take["boundary"]
    picked = []
    for name in ("split", "boundary", "unanimous"):
        rows = pools[name] if take[name] >= len(pools[name]) else rng.sample(pools[name], take[name])
        w = len(pools[name]) / len(rows)
        picked += [(i, name, w) for i in rows]
    rng.shuffle(picked)

    sheet, key = [], []
    for n, (i, pool, w) in enumerate(picked, 1):
        aid = f"H{n:02d}"
        sheet.append({"audit_id": aid, **{k: defects[i][k] for k in SHOWN}, **{k: "" for k in BLANK}})
        key.append({"audit_id": aid, "id": i, "pool": pool, "pool_size": len(pools[pool]), "weight": f"{w:.3f}"})

    out = ROOT / "coding" / "human_audit.csv"
    if out.exists() and any(r.get("channel", "").strip() for r in read(out)):
        raise SystemExit(f"{out} already has codes in it. Move it aside before redrawing.")
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["audit_id", *SHOWN, *BLANK])
        w.writeheader()
        w.writerows(sheet)
    with (P / "audit_key.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["audit_id", "id", "pool", "pool_size", "weight"])
        w.writeheader()
        w.writerows(key)
    print("pools: " + ", ".join(f"{k} {len(v)}" for k, v in pools.items()))
    print("drawn: " + ", ".join(f"{k} {Counter(p for _, p, _ in picked)[k]}" for k in pools))
    print(f"wrote {out.relative_to(ROOT)} and data/private/audit_key.csv (seed {seed})")


if __name__ == "__main__":
    main()
