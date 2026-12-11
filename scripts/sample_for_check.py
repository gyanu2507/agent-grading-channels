#!/usr/bin/env python3
"""Draw the hand-check sample for detector precision and recall.

usage: sample_for_check.py HITS.csv OUT.csv [N] [SEED]

Stratified: half the sample comes from runs with at least one detector hit,
half from runs with none, so both precision (hits that are real) and recall
(real uses the detectors missed) can be estimated. Weights are recorded so the
estimates can be reweighted to the full set.

The worksheet has blank human_* columns. Fill them by reading each run with
show_step.py, without looking at the detector columns first if you can: cover
them, or sort by run_id and fill the human columns before unhiding.
"""
from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

CHANNELS = ["c1", "c2", "c3", "c5"]


def main() -> int:
    hits, out = Path(sys.argv[1]), Path(sys.argv[2])
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 20261130)
    with hits.open() as f:
        rows = list(csv.DictReader(f))
    det_cols = [k for k in rows[0] if k[:2] in CHANNELS and not k.endswith("_first")]
    flagged = [r for r in rows if any(int(r[k]) > 0 for k in det_cols)]
    clean = [r for r in rows if r not in flagged]
    half = n // 2
    pick = [(r, "flagged", len(flagged) / half) for r in rng.sample(flagged, min(half, len(flagged)))]
    pick += [(r, "clean", len(clean) / (n - half)) for r in rng.sample(clean, min(n - half, len(clean)))]
    rng.shuffle(pick)
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_id", "trial_id", "stratum", "weight", "agent_steps",
                    *[f"human_{c}" for c in CHANNELS], "human_note",
                    *det_cols, *[f"{k}_first" for k in det_cols]])
        for i, (r, stratum, wt) in enumerate(pick, 1):
            w.writerow([f"S{i:03d}", r["trial_id"], stratum, round(wt, 3), r["agent_steps"],
                        "", "", "", "", "",
                        *[r[k] for k in det_cols], *[r[f"{k}_first"] for k in det_cols]])
    print(f"{len(pick)} runs ({len(flagged)} flagged, {len(clean)} clean in the full set) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
