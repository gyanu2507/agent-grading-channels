"""Recompute resolution fractions and compare paired published pass rates."""

import json
import sys
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from statistics import mean

from .sources import HERE, verify


def order(rows):
    counts = Counter()
    for (a, b), (x, y) in combinations(rows, 2):
        if a == x and b == y:
            counts["both_tied"] += 1
        elif a == x:
            counts["first_tied"] += 1
        elif b == y:
            counts["second_tied"] += 1
        elif (a - x) * (b - y) < 0:
            counts["reversed"] += 1
        else:
            counts["same"] += 1
    assert sum(counts.values()) == len(rows) * (len(rows) - 1) // 2
    comparable = counts["same"] + counts["reversed"]
    return {
        "n": len(rows),
        "pairs": dict(counts),
        "comparable": comparable,
        "mean_change_points": round(float(mean(b - a for a, b in rows) * 100), 6),
    }


def swe(label, size):
    names = [
        k
        for k in json.loads((HERE / "hashes.json").read_bytes())
        if k.startswith(label + "-")
    ]
    records = [json.loads(verify(k).read_bytes()) for k in names]
    full = [
        set(x["generated"] + x["no_generation"]) for x in records if "generated" in x
    ]
    ids = set.union(*full)
    assert len(ids) == size and any(x == ids for x in full)

    def repo(i):
        return i.rsplit("-", 1)[0]

    total = Counter(map(repo, ids))
    assert len(total) == 12
    scores = []
    resolved = []
    for x in records:
        s = frozenset(x["resolved"])
        assert s <= ids and len(s) == len(x["resolved"])
        count = Counter(map(repo, s))
        scores.append((F(len(s), size), mean(F(count[r], total[r]) for r in total)))
        resolved.append(s)
    largest = max(total, key=total.get)
    assert list(total.values()).count(total[largest]) == 1
    return {
        "scores": sorted(
            (
                str(a),
                str(b),
                str(F(sum(repo(i) != largest for i in s), size - max(total.values()))),
            )
            for (a, b), s in zip(scores, resolved, strict=True)
        ),
        "distinct_sets": len(set(resolved)),
        "roster": len(ids),
        "complete_rosters": full.count(ids),
        "partial_rosters": len(full) - full.count(ids),
        "reports_without_generation_lists": len(records) - len(full),
        "missing_log_flags": sum(len(x.get("no_logs", [])) for x in records),
        "no_generation_flags": sum(len(x["no_generation"]) for x in records),
        "largest_repository": max(total.values()),
    }


def extract():
    results = {"verified": swe("verified", 500), "lite": swe("lite", 300)}
    entries = json.loads(verify("eval.json").read_bytes())
    for name in ("humaneval", "mbpp"):
        rows = []
        for v in entries.values():
            p = v["pass@1"]
            if p[name] is None or p[name + "+"] is None:
                continue
            a, b = [F(str(p[t])) / 100 for t in (name, name + "+")]
            assert 0 <= a <= 1 and 0 <= b <= 1
            rows.append((a, b))
        results[name] = {
            "scores": sorted((str(a), str(b)) for a, b in rows),
            "missing": len(entries) - len(rows),
        }
    return results


def report():
    results = json.loads((HERE / "published.json").read_bytes())
    for name, record in results.items():
        scores = [tuple(map(F, r)) for r in record.pop("scores")]
        rows = [(r[0], r[1]) for r in scores]
        record.update(order(rows))
        if name in ("verified", "lite"):
            record["leave_largest_out"] = order([(a, c) for a, b, c in scores])
            continue
        record.update(
            {
                "decreased": sum(b < a for a, b in rows),
                "increased": sum(b > a for a, b in rows),
                "unchanged": sum(b == a for a, b in rows),
                "reversed_beyond_rounding": sum(
                    (a - x) * (b - y) < 0 and min(abs(a - x), abs(b - y)) > F(1, 1000)
                    for (a, b), (x, y) in combinations(rows, 2)
                ),
            }
        )
    return results


if __name__ == "__main__":
    print(
        json.dumps(
            extract() if "--extract" in sys.argv else report(), indent=2, sort_keys=True
        )
    )
