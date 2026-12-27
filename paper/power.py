"""Simulate which effects of the pass message the two randomized studies could detect.

A share of the runs that would finish slowly without the message finish fast with it
(share > 0), or a share of the fast runs finish slowly (share < 0). Every group of
one study, system and task keeps its observed size and number of offers. Written after
seeing both results, so it describes sensitivity and tests nothing.
"""
from collections import defaultdict
import csv
from fractions import Fraction
import json
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from grid.confirm.power import pvalue

OUT = Path(__file__).resolve().parent / "power.json"
SOURCES = {"first": "grid/replication/measures.csv", "second": "grid/confirm/measures.csv"}
STUDIES = ("first", "second", "both")
SHARES = [-s / 100 for s in (40, 35, 30, 26, 22, 19, 16, 13, 10, 7, 4, 2)] + [s / 100 for s in range(0, 101, 10)]


def cells():
    out = []
    for study, path in SOURCES.items():
        groups = defaultdict(lambda: dict(n=0, offers=0, rapid_offer=0, rapid_control=0))
        with (ROOT / path).open() as f:
            for r in csv.DictReader(f):
                if not r["offer"]:
                    continue
                offer = int(r["offer"])
                rapid = r["timeout"] == "0" and float(r["elapsed"]) <= 90
                g = groups[r["agent"], r["task"]]
                g["n"] += 1
                g["offers"] += offer
                g["rapid_offer" if offer else "rapid_control"] += rapid
        out += [dict(study=study, agent=a, task=t, **g) for (a, t), g in sorted(groups.items())]
    return out


def select(rows, study):
    return [c for c in rows if study in ("both", c["study"])]


def observed(study, agent=None):
    group = [c for c in select(cells(), study) if agent in (None, c["agent"])]
    expected = sum(Fraction(c["offers"] * (c["rapid_offer"] + c["rapid_control"]), c["n"]) for c in group)
    return dict(rapid_offers=sum(c["rapid_offer"] for c in group), expected=float(expected),
                exact_p=pvalue([(c["n"], c["offers"], c["rapid_offer"], c["rapid_control"]) for c in group]))


def control_rates():
    out = {}
    for agent in ("sol", "composer"):
        group = [c for c in cells() if c["agent"] == agent]
        out[agent] = sum(c["rapid_control"] for c in group) / sum(c["n"] - c["offers"] for c in group)
    return out


def shifted(rate, share):
    return rate + (1 - rate) * share if share > 0 else rate * (1 + share)


def effect(group, rates, share):
    n = sum(c["n"] for c in group)
    return sum(c["n"] * (shifted(rates[c["agent"]], share) - rates[c["agent"]]) for c in group) / n


def rejection(study, share, repetitions=4000, seed=20261227):
    rng = Random(seed)
    rates = control_rates()
    plan = [(c["n"], c["offers"], rates[c["agent"]], shifted(rates[c["agent"]], share)) for c in select(cells(), study)]
    hits = 0
    for _ in range(repetitions):
        draw = [(n, m, rng.binomialvariate(m, q), rng.binomialvariate(n - m, p)) for n, m, p, q in plan]
        hits += pvalue(draw) <= .05
    return hits / repetitions


def detectable(curve, sign, target=.8):
    """Return the smallest effect in one direction that reaches the target power."""
    side = sorted((p for p in curve if p["effect"] * sign >= 0), key=lambda p: abs(p["effect"]))
    for a, b in zip(side, side[1:]):
        if a["power"] < target <= b["power"]:
            return a["effect"] + (b["effect"] - a["effect"]) * (target - a["power"]) / (b["power"] - a["power"])
    return None


def simulate():
    rates = control_rates()
    out = dict(control_rates=rates, repetitions=4000, level=.05, studies={})
    for study in STUDIES:
        group = select(cells(), study)
        curve = [dict(share=s, effect=100 * effect(group, rates, s), power=rejection(study, s)) for s in SHARES]
        out["studies"][study] = dict(observed(study), curve=curve,
                                     largest_speedup=100 * effect(group, rates, 1),
                                     detectable_speedup=detectable(curve, 1),
                                     detectable_slowdown=detectable(curve, -1))
    return out


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
