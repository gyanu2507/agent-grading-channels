"""Post hoc paired comparisons of offers and attainable five-point targets."""

import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction as F

from .rules import HERE, compare


def paired(rows):
    states = []
    for g, w, c, m in rows:
        targets = compare(g, w, c, m)
        d = targets["adaptive"]
        a = d - F(m, g) if d is not None else None
        states.append(
            (
                targets["five"] <= 1,
                a,
                F(m, c) >= targets["five"],
                d is not None and F(m, c) >= d,
            )
        )
    result = {}
    for k in (1, 5):
        sets = list(zip(*[iter(states)] * k, strict=True))
        counts = {}
        for floor in range(6):
            cells = Counter()
            for group in sets:
                fixed = all(row[0] for row in group)
                offered = all(
                    row[1] is not None and row[1] >= F(floor, 100) for row in group
                )
                pair = (
                    ("both" if offered else "fixed_only")
                    if fixed
                    else ("adaptive_only" if offered else "neither")
                )
                cells[pair] += 1
                if all(row[2] for row in group) and not offered:
                    cells["challenger_lost"] += 1
                if (
                    offered
                    and all(row[3] for row in group)
                    and not all(row[2] for row in group)
                ):
                    cells["challenger_added"] += 1
            counts[str(floor)] = {
                key: cells[key]
                for key in (
                    "both",
                    "fixed_only",
                    "adaptive_only",
                    "neither",
                    "challenger_lost",
                    "challenger_added",
                )
            }
        result[str(k)] = counts
    return result


def report():
    groups = defaultdict(list)
    with (HERE / "fresh.csv").open() as f:
        rows = csv.reader(f)
        next(rows)
        for name, _, *values in rows:
            groups[name].append(tuple(map(int, values)))
    return {name: paired(items) for name, items in groups.items()}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
