"""Compare matching sets of seeds under the prospective extension plan."""

import csv
import json
from collections import Counter
from math import comb, fsum
from pathlib import Path

if __package__:
    from .panel_check import SEEDS, TASKS, summarize
else:
    from panel_check import SEEDS, TASKS, summarize

HERE = Path(__file__).resolve().parent
ALPHA = 0.05
SKIP = 10


def lower(k, n, alpha):
    """Invert the upper binomial tail to get a one-sided lower limit."""
    assert 0 <= k <= n and 0 < alpha < 1
    if not k:
        return 0.0
    low, high = 0.0, 1.0
    terms = [(i, comb(n, i)) for i in range(k, n + 1)]
    for _ in range(60):
        p = (low + high) / 2
        tail = fsum(a * p**i * (1 - p) ** (n - i) for i, a in terms)
        if tail < alpha:
            low = p
        else:
            high = p
    return low


def paired(fit, other):
    assert len(fit) == len(other)
    a = sum(x and not y for x, y in zip(fit, other, strict=True))
    b = sum(y and not x for x, y in zip(fit, other, strict=True))
    p = sum(comb(a + b, i) for i in range(a, a + b + 1)) / 2 ** (a + b)
    return {
        "fit_only": a,
        "other_only": b,
        "p": p,
        "adjusted_p": min(1, (len(TASKS) - 1) * p),
    }


def panels(status):
    assert len(status) % 5 == 0
    assert set(status) <= {"feasible", "blocked", "unresolved"}
    out = []
    for j in range(0, len(status), 5):
        group = status[j : j + 5]
        if "blocked" in group:
            out.append("blocked")
        elif "unresolved" in group:
            out.append("unresolved")
        else:
            out.append("feasible")
    return out


def counts(groups):
    tally = Counter(groups)
    return {k: tally[k] for k in ("blocked", "feasible", "unresolved")}


def fitting(rows):
    assert [int(r["seed"]) for r in rows] == list(SEEDS)
    result = []
    for r in rows:
        g, c = int(r["greedy_cost"]), int(r["verified_cost"])
        assert 0 < c <= g
        failed = 20 * c > 19 * g
        assert int(r["impossible"]) == int(r["second_search"]) == failed
        assert r["full_search"] in ("0", "1")
        assert not failed or r["full_search"] == "1"
        result.append("blocked" if failed else "feasible")
    return result


def analyze(rows, fit):
    summarize(rows)
    inputs = {"fit": fitting(fit)}
    for name in TASKS:
        if name != "fit":
            # A missed witness is not a proof of failure.
            inputs[name] = [
                "feasible" if r["accepted"] == "1" else "unresolved"
                for r in rows
                if r["task"] == name and r["split"] == "fresh"
            ]
    sets = {t: panels(v) for t, v in inputs.items()}
    assert all(len(s) == 100 for s in sets.values())
    n = len(sets["fit"]) - SKIP
    planned = {
        t: [(v == "blocked" if t == "fit" else v != "feasible") for v in s[SKIP:]]
        for t, s in sets.items()
    }
    out = {}
    for t in TASKS:
        x = sum(planned[t])
        out[t] = {
            "inputs": counts(inputs[t]),
            "all": counts(sets[t]),
            "new": counts(sets[t][SKIP:]),
        }
        if t == "fit":
            out[t]["lower"] = lower(x, n, ALPHA / len(TASKS))
        else:
            out[t]["upper"] = 1 - lower(n - x, n, ALPHA / len(TASKS))
            out[t]["paired"] = paired(planned["fit"], planned[t])
    for name in TASKS:
        if name != "fit":
            out[name]["gap_lower"] = out["fit"]["lower"] - out[name]["upper"]
    out["fit"]["histogram"] = dict(
        sorted(
            Counter(
                inputs["fit"][i : i + 5].count("blocked") for i in range(0, 500, 5)
            ).items()
        )
    )
    out["fit"]["smaller_margins"] = {}
    for k in range(6):
        bad = set()
        for i, r in enumerate(fit):
            g, c = int(r["greedy_cost"]), int(r["verified_cost"])
            if 100 * c > (100 - k) * g if k else c == g:
                assert r["full_search"] == "1"
                bad.add(i // 5)
        out["fit"]["smaller_margins"][str(k) if k else "strict"] = len(bad)
    for name in TASKS:
        if name != "fit":
            out[name]["one_point_inputs"] = sum(
                100 * int(r["cost"]) <= 99 * int(r["greedy"])
                for r in rows
                if r["task"] == name and r["split"] == "fresh"
            )
    return out


def report():
    with (HERE / "panels.csv").open() as f, (HERE / "matched-fit.csv").open() as g:
        return analyze(list(csv.DictReader(f)), list(csv.DictReader(g)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    print(json.dumps(report(), indent=2, allow_nan=False))
