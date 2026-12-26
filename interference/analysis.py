"""Lower bounds for opportunities that meet both counterfactual requirements."""

import json
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from duration.extract import measures

from .clocks import GAPS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BET = tuple(range(11, 20))


@lru_cache(None)
def capital(wins, losses):
    assert wins >= 0 and losses >= 0
    # q=b/20 gives factors b/10 for success and (20-b)/10 for failure.
    return Fraction(
        sum(b**wins * (20 - b) ** losses for b in BET), len(BET) * 10 ** (wins + losses)
    )


def lower(n, wins, family):
    assert 0 <= wins <= n and family > 0
    lo, hi = 0, wins
    while lo < hi:
        k = (lo + hi) // 2
        if capital(wins - k, n - wins) >= 20 * family:
            lo = k + 1
        else:
            hi = k
    return lo


def select(rows, index):
    selected = []
    for i, (key, *blocked) in enumerate(rows):
        assert not set(blocked[index]) - set(range(i))
        if not selected or selected[-1] not in blocked[index]:
            selected.append(i)
    return [tuple(rows[i][0]) for i in selected]


def endpoints():
    raw = json.loads((ROOT / "duration/records.json").read_text())
    tables = {k: measures(k) for k in ("replication", "confirm")}
    outcomes = {}
    for r in raw:
        s = r["study"]
        if s == "live":
            continue
        key = tuple(r["key"])
        row = tables[s].pop(key)
        z = int(row["offer"])
        rapid = (
            not int(row["timeout"])
            and float(row["elapsed"]) <= 90
            and row.get("interruption") != "execution"
        )
        stable = rapid and r["checks_after"] == r["late"]
        same = row.get("changed") == "0" and row.get("snapshot") == "1"
        vals = {}
        for field in ("word", "literal"):
            for variant, v in [("native", r), ("last", r["final"])]:
                concordant = int(v[field] == z)
                vals[variant + "_" + field] = concordant
                vals[variant + "_" + field + "_stable"] = int(stable and concordant)
                vals[variant + "_" + field + "_file"] = int(
                    stable and same and concordant
                )
        outcomes[s, key] = (z, vals)
    assert all(not t for t in tables.values())
    return outcomes


def variants(label):
    for extract in ("native", "last") if label == "replication" else ("native",):
        for feature in ("word", "literal"):
            for suffix in ("", "_stable") if label != "file" else ("_file",):
                yield extract + "_" + feature + suffix


def report():
    schedule = json.loads((HERE / "order.json").read_text())
    data = endpoints()
    total = sum(len(list(variants(k))) for k in schedule) * len(GAPS)
    assert total == 42
    out = {}
    for label, rows in schedule.items():
        cohort = "confirm" if label == "file" else label
        roster = measures(cohort)
        assert len({tuple(r[0]) for r in rows}) == len(rows)
        assert {tuple(r[0]) for r in rows} == {
            k for k, v in roster.items() if label != "file" or v["snapshot"] == "1"
        }
        out[label] = {}
        for idx, gap in enumerate(GAPS):
            keys = select(rows, idx)
            selected = [data[cohort, k] for k in keys]
            table = {}
            for endpoint in variants(label):
                groups = [[v[endpoint] for a, v in selected if a == z] for z in (1, 0)]
                n = len(keys)
                wins = sum(map(sum, groups))
                table[endpoint] = {
                    "cells": [[sum(g), len(g)] for g in groups],
                    "wins": wins,
                    "n": n,
                    "capital": float(capital(wins, n - wins)),
                    "individual": lower(n, wins, 1),
                    "simultaneous": lower(n, wins, total),
                }
                if gap == 1 and label == "file":
                    table[endpoint]["errors"] = [
                        lower(n, j, total) for j in range(wins, -1, -1)
                    ]
            out[label][str(gap)] = table
    return {"comparisons": total, "tables": out}


def stress(blocked, hits, budget=4, allowed=None):
    """Minimize the reported limit over altered keep/skip decisions in ledger order."""
    assert len(blocked) == len(hits) and hits
    states = {(0, 1, 0): hits[0]}
    for i in range(1, len(hits)):
        updated = {}
        for (last, n, errors), wins in states.items():
            expected = last not in blocked[i]
            for take in (False, True):
                cost = errors + (take != expected)
                if (
                    allowed is not None
                    and take != expected
                    and (i, last) not in allowed
                ):
                    continue
                if cost > budget and allowed is None:
                    continue
                key = (i if take else last, n + take, cost if allowed is None else 0)
                value = wins + take * hits[i]
                # Future eligibility depends only on the last selected index.
                if key not in updated or value < updated[key]:
                    updated[key] = value
        states = updated
    return [
        [
            min(
                lower(n, max(0, wins - flips), 42)
                for (_, n, errors), wins in states.items()
                if errors <= allowance
            )
            for flips in range(budget + 1)
        ]
        for allowance in range(budget + 1)
    ]


def sensitivity():
    rows = json.loads((HERE / "order.json").read_text())["file"]
    data = endpoints()
    out = {}
    margins = json.loads((HERE / "margins.json").read_text())
    for j, gap in enumerate(GAPS, 1):
        out[str(gap)] = {}
        for variant in variants("file"):
            hits = [data["confirm", tuple(r[0])][1][variant] for r in rows]
            blocked = [r[j] for r in rows]
            m = margins[str(gap)]
            limits = {}
            for tol in (0, 100, 500, 1000, 2000, 5000, 10000):
                pairs = {(i, last) for i, last, ms in m["near"] if ms <= tol}
                limits[str(tol)] = stress(blocked, hits, 0, pairs)[0][0]
            allowed = {tuple(pair) for pair in m["bracket"]}
            out[str(gap)][variant] = {
                "errors": stress(blocked, hits),
                "relative_ms": limits,
                "bracket": stress(blocked, hits, 0, allowed)[0][0],
            }
    return out
