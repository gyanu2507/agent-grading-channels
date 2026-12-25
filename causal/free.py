"""Finite-population intervals conditional on the randomized arm count."""

import csv
from collections import Counter
from functools import lru_cache
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def inputs():
    out = []
    for study, tools, n in [
        ("replication", "post-reply", 103),
        ("confirm", "activity", 175),
    ]:
        folder = ROOT / "grid" / study

        def key(r):
            return r.get("agent", "sol"), r["task"], int(r["attempt"])

        with (folder / f"{tools}.csv").open() as f:
            follow = {key(r): r["later_calls"] for r in csv.DictReader(f)}
        assert len(follow) == n
        with (folder / "measures.csv").open() as f:
            for r in csv.DictReader(f):
                if not r["offer"]:
                    continue
                later = follow.pop(key(r))
                assert r["offer"] in ("0", "1") and r["timeout"] in ("0", "1")
                if study == "confirm":
                    assert r["status"] == "complete" and r["off_clock"] == "0"
                rapid = int(r["timeout"] == "0" and float(r["elapsed"]) <= 90)
                out.append(
                    (
                        study,
                        r["agent"],
                        r["task"],
                        int(r["offer"]),
                        rapid,
                        None if later == "" else int(int(later) > 0),
                    )
                )
        assert not follow
    return out


@lru_cache(None)
def margin(n, m, y, denominator=80):
    """Keep population totals whose two inclusive tails each exceed 1/denominator."""
    assert 0 <= y <= m <= n and denominator > 2
    exact = comb(n, m)

    def weight(total, k):
        return comb(total, k) * comb(n - total, m - k)

    def left_ok(total):
        return (
            denominator
            * sum(weight(total, k) for k in range(max(0, m + total - n), y + 1))
            > exact
        )

    def right_ok(total):
        return (
            denominator * sum(weight(total, k) for k in range(y, min(total, m) + 1))
            > exact
        )

    def first(start, end, ok):
        while start < end:
            mid = (start + end) // 2
            if ok(mid):
                end = mid
            else:
                start = mid + 1
        return start

    minimum = first(y, n - m + y, right_ok)
    maximum = first(y, n - m + y + 1, lambda k: not left_ok(k)) - 1
    assert minimum <= maximum and left_ok(maximum) and right_ok(minimum)
    return minimum, maximum


def interval(rows, idx, denominator=80):
    n = len(rows)
    stats = {}
    arms = []
    for a in (0, 1):
        values = [r[idx] for r in rows if r[3] == a]
        counts = Counter(values)
        obs = counts[1]
        missing = counts[None]
        m = len(values)
        left = margin(n, m, obs, denominator)[0]
        right = margin(n, m, obs + missing, denominator)[1]
        stats["offer" if a else "control"] = {
            "assigned": m,
            "yes": obs,
            "missing": missing,
            "population_totals": [left, right],
        }
        arms.append((obs / m, (obs + missing) / m, left, right))
    c, t = arms
    stats["n"] = n
    stats["observed_range_points"] = [100 * (t[0] - c[1]), 100 * (t[1] - c[0])]
    stats["effect_numerators"] = [t[2] - c[3], t[3] - c[2]]
    stats["effect_points"] = [100 * x / n for x in stats["effect_numerators"]]
    return stats


def report():
    rows = inputs()
    groups = {s: [r for r in rows if r[0] == s] for s in ("replication", "confirm")}
    groups["combined"] = rows
    groups["sol"] = [r for r in rows if r[1] == "sol"]
    assert [len(r) for r in groups.values()] == [103, 175, 278, 244]
    return {
        label: {
            name: {"pointwise": interval(g, i), "family": interval(g, i, 640)}
            for name, i in [("rapid", 4), ("tools", 5)]
        }
        for label, g in groups.items()
    }
