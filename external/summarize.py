"""Finite-population pass feasibility from aggregate pairs of baseline cost bands."""

import csv
import json
from collections import Counter
from math import comb
from pathlib import Path

BANDS = ("tie", "below_one", "one_to_five", "at_least_five")
SIZES = {"TSP": 49, "T": 80, "U": 80}
HERE = Path(__file__).resolve().parent


def panels(n, blocked, needed):
    """Count every unordered five-input subset once."""
    if not (0 <= blocked <= n and n >= 5 and 1 <= needed <= 5):
        raise ValueError("Check population size, blocked count and required passes")
    return sum(
        comb(blocked, k) * comb(n - blocked, 5 - k) for k in range(6 - needed, 6)
    )


def summarize(pairs):
    n = sum(pairs.values())
    total = comb(n, 5)
    out = {"inputs": n, "sets": total}
    for j, name in enumerate(("baseline", "alternative")):
        bands = Counter()
        for pair, freq in pairs.items():
            bands[pair[j]] += freq
        at_five = n - bands[BANDS[3]]
        at_one = bands["tie"] + bands["below_one"]
        out[name] = {}
        for rule, b, r in (
            ("original", at_five, 5),
            ("one_point", at_one, 5),
            ("strict", bands["tie"], 5),
            ("capped", 0, 5),
            ("four_of_five", at_five, 4),
        ):
            numerator = panels(n, b, r)
            out[name][rule] = {
                "blocked_inputs": b,
                "blocked_sets": numerator,
                "share": numerator / total,
            }
    out["newly_blocked"] = sum(
        k for (a, b), k in pairs.items() if a == BANDS[3] and b != BANDS[3]
    )
    out["newly_feasible"] = sum(
        k for (a, b), k in pairs.items() if a != BANDS[3] and b == BANDS[3]
    )
    return out


def report(path=HERE / "counts.csv"):
    counts = {k: Counter() for k in SIZES}
    with path.open(newline="") as stream:
        rd = csv.reader(stream)
        if next(rd) != ["population", "baseline", "alternative", "count"]:
            raise ValueError("Invalid columns")
        for group, a, b, k in rd:
            if (
                group not in counts
                or a not in BANDS
                or b not in BANDS
                or (a, b) in counts[group]
                or int(k) <= 0
            ):
                raise ValueError("Invalid aggregate row")
            counts[group][a, b] = int(k)
    if any(sum(counts[k].values()) != n for k, n in SIZES.items()):
        raise ValueError("Population size mismatch")
    counts["packing"] = counts["T"] + counts["U"]
    return {k: summarize(rows) for k, rows in counts.items()}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
