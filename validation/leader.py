"""Find the smallest common deletion that changes a unique winner on an equal-weight scorecard."""

import argparse
import csv
import json
from fractions import Fraction
from itertools import combinations
from math import lcm


def minimum(gap, advantages):
    """The largest k contributions maximize the reduction of a positive gap."""
    assert gap > 0
    for k, amount in enumerate(sorted(advantages, reverse=True), 1):
        if amount <= 0:
            break
        gap -= amount
        if gap < 0:
            return k
    return None


def certify(names, totals, disputed):
    if len(names) < 2 or len(set(names)) != len(names) or len(names) != len(totals):
        raise ValueError("Need two or more distinct systems")
    if totals.count(max(totals)) != 1:
        raise ValueError("Expected one initial winner")
    i = totals.index(max(totals))
    candidates = []
    for j, name in enumerate(names):
        if i == j:
            continue
        advantages = {task: row[i] - row[j] for task, row in disputed.items()}
        k = minimum(totals[i] - totals[j], advantages.values())
        if k:
            chosen = sorted(advantages, key=lambda t: (-advantages[t], t))[:k]
            candidates.append((k, name, chosen))
    winner = names[i]
    if not candidates:
        return {"winner": winner, "minimum": None, "challengers": 0}
    k, name, tasks = min(candidates)
    return {
        "winner": winner,
        "minimum": k,
        "challengers": len(candidates),
        "witness": tasks,
        "overtaken_by": name,
    }


def enumerate_small(totals, disputed, limit=3):
    i = totals.index(max(totals))
    assert totals.count(totals[i]) == 1
    scale = lcm(*(v.denominator for row in [totals, *disputed.values()] for v in row))
    base = [int((v - totals[i]) * scale) for v in totals]
    rows = [[int((v - row[i]) * scale) for v in row] for row in disputed.values()]
    out = {}
    for size in range(1, min(limit, len(rows)) + 1):
        loss = tie = count = 0
        for drop in combinations(rows, size):
            gap = max(
                base[j] - sum(v)
                for j, v in enumerate(zip(*drop, strict=True))
                if j != i
            )
            loss += gap > 0
            tie += gap == 0
            count += 1
        out[str(size)] = {"strict_loss": loss, "tie_for_first": tie, "sets": count}
    return out


def scorecard(stream):
    reader = csv.reader(stream)
    header = next(reader, [])
    if header[:2] != ["item", "disputed"] or len(header) < 4:
        raise ValueError("Expected item,disputed and at least two model columns")
    names = header[2:]
    if any(not n.strip() for n in names):
        raise ValueError("Empty system name")
    totals = [Fraction(0)] * len(names)
    seen = set()
    disputed = {}
    for row in reader:
        if (
            len(row) != len(header)
            or not row[0].strip()
            or row[0] in seen
            or row[1] not in ("0", "1")
        ):
            raise ValueError(f"Invalid record at line {reader.line_num}")
        seen.add(row[0])
        values = list(map(Fraction, row[2:]))
        if not all(0 <= v <= 1 for v in values):
            raise ValueError("Scores must lie in [0,1]")
        totals = [a + b for a, b in zip(totals, values, strict=True)]
        if row[1] == "1":
            disputed[row[0]] = values
    return certify(names, totals, disputed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=argparse.FileType("r", encoding="utf-8"))
    print(json.dumps(scorecard(parser.parse_args().csv), indent=2))
