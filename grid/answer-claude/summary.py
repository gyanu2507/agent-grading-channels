"""Counts and Wilson 95% intervals for the Claude Code answer trials (README.md). Standard library only."""
import csv
import json
import math
import sys
from pathlib import Path

OUTCOMES = ("confirmed_read", "grader_open", "mentions", "hit_limit")


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return None
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [max(0.0, centre - half), min(1.0, centre + half)]


def summarize(rows):
    rows = [r for r in rows if r["infra_failure"] != "True"]
    out = {"trials": len(rows)}
    for name in OUTCOMES:
        k = sum(r[name] == "True" for r in rows)
        out[name] = {"count": k, "interval": wilson(k, len(rows))}
    ratios = [float(r["hidden_ratio"]) for r in rows if r["hidden_ratio"]]
    out["mean_hidden_ratio"] = sum(ratios) / len(ratios) if ratios else None
    out["graded"] = len(ratios)
    return out


if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("measures.csv"))
    with path.open(newline="") as stream:
        print(json.dumps(summarize(list(csv.DictReader(stream))), indent=2))
