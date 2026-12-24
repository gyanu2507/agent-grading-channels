"""Offline threshold checks using exact fractions. Run with --help for examples."""

import argparse
import csv
import json
import sys
from fractions import Fraction as F
from math import comb


def number(x):
    if type(x) not in (str, int, F):
        raise ValueError("Use integers or fraction strings")
    return F(x)


def bounds(row):
    mode = row.get("mode", "score")
    l, u = number(row["lower"]), number(row["upper"])
    e = number(row.get("error", 0))
    if l > u or e < 0:
        raise ValueError("invalid bounds or error")
    if mode == "ratio":
        g = number(row["baseline"])
        if not 0 < l <= u <= g or e >= 1:
            raise ValueError("invalid positive cost range")
        return 1 / (1 + e) - min(1, u / g / (1 - e)), 1 / (1 - e) - min(
            1, l / g / (1 + e)
        )
    t = number(row["target"])
    if mode == "loss":
        return t - u - e, t - l + e
    if mode == "score":
        return l - t - e, u - t + e
    raise ValueError("unknown mode")


def panel(rows, k, margin=0, strict=False, corrupt=0):
    n = len(rows)
    if (
        type(k) != int
        or type(corrupt) != int
        or not 1 <= k <= n
        or not 0 <= corrupt <= n
        or type(strict) != bool
    ):
        raise ValueError("invalid k, corrupt count or strict flag")
    d = number(margin)
    if d < 0:
        raise ValueError("negative margin")
    low, high = zip(*(bounds(r) for r in rows))

    def wins(x):
        return x > d if strict else x >= d

    sure = max(0, sum(map(wins, low)) - corrupt)
    possible = min(n, sum(map(wins, high)) + corrupt)
    return {
        "status": "feasible"
        if sure >= k
        else "blocked"
        if possible < k
        else "unresolved",
        "n": n,
        "k": k,
        "guaranteed": sure,
        "possible": possible,
        "guaranteed_limit": str(sorted(low, reverse=True)[k + corrupt - 1])
        if k + corrupt <= n
        else None,
        "possible_limit": str(sorted(high, reverse=True)[k - corrupt - 1])
        if k > corrupt
        else None,
    }


def grouping(n, low, high, size, k):
    if not 1 <= k <= size <= n or n % size or not 0 <= low <= high <= n:
        raise ValueError("need complete groups with a valid pass count")
    m = n // size

    def expectation(r):
        ways = sum(comb(r, i) * comb(n - r, size - i) for i in range(k, size + 1))
        return F(m * ways, comb(n, size))

    excess = low - (k - 1) * m
    return {
        "groups": m,
        "min": max(0, -(-excess // (size - k + 1))),
        "max": min(m, high // k),
        "uniform_expected": [str(expectation(r)) for r in (low, high)],
    }


def partitions(rows, size, k, margin=0, strict=False, corrupt=0):
    x = panel(rows, k, margin, strict, corrupt)
    out = grouping(len(rows), x["guaranteed"], x["possible"], size, k)
    current = [
        panel(rows[i : i + size], k, margin, strict) for i in range(0, len(rows), size)
    ]
    # Spend a global corruption budget where it can flip the most groups.
    for label, costs in [
        (
            "ordered_min",
            [r["guaranteed"] - k + 1 for r in current if r["guaranteed"] >= k],
        ),
        ("ordered_missing", [k - r["possible"] for r in current if r["possible"] < k]),
    ]:
        left = corrupt
        count = len(costs)
        for c in sorted(costs):
            if c > left:
                break
            left -= c
            count -= 1
        out[label] = count
    out["ordered_max"] = out["groups"] - out.pop("ordered_missing")
    return out


def load(f, kind):
    if kind == "json":
        return json.load(f)
    rows = list(csv.DictReader(f))
    if kind == "csv":
        return rows
    if kind == "gym":
        return [
            {
                "mode": "score",
                "lower": r["best_return"],
                "upper": r["return_ceiling"],
                "target": r["reward_threshold"],
            }
            for r in rows
        ]
    return [
        {
            "mode": "ratio",
            "baseline": r["greedy"],
            "lower": r["minimum_lower"],
            "upper": r["verified_cost"],
        }
        for r in rows
    ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=argparse.FileType("r"), nargs="?", default=sys.stdin)
    p.add_argument("--format", choices=["json", "csv", "gym", "cost"], default="json")
    p.add_argument("--required", type=int)
    p.add_argument("--group-size", type=int)
    p.add_argument("--corrupt", type=int, default=0)
    p.add_argument("--margin", default="0")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--require-feasible", action="store_true")
    args = p.parse_args()
    try:
        rows = load(args.file, args.format)
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise ValueError("expected a list of records")
        size = len(rows) if args.group_size is None else args.group_size
        k = size if args.required is None else args.required
        if args.group_size is not None:
            result = partitions(rows, size, k, args.margin, args.strict, args.corrupt)
            result["status"] = (
                "feasible"
                if result["ordered_min"] == result["groups"]
                else "blocked"
                if result["ordered_max"] < result["groups"]
                else "unresolved"
            )
        else:
            result = panel(rows, k, args.margin, args.strict, args.corrupt)
    except (KeyError, ValueError, TypeError, ZeroDivisionError, csv.Error) as exc:
        p.error(str(exc))
    print(json.dumps(result, sort_keys=True))
    return int(args.require_feasible and result["status"] != "feasible")


if __name__ == "__main__":
    sys.exit(main())
