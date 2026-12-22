"""Independently check the registered test using counts of possible assignments."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import json
from math import comb, isclose, isfinite
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "grid/replication"
TASKS = ("cache", "codec", "crashsafe", "fit", "pack", "replay", "route", "sched")


def read(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 192
    assert {(r["agent"], r["task"], int(r["attempt"])) for r in rows} == {
        (a, t, n) for a in ("sol", "composer") for t in TASKS for n in range(1, 13)}
    for r in rows:
        assert r["timeout"] in ("0", "1") and r["offer"] in ("", "0", "1")
        if r["score"]:
            assert isfinite(float(r["score"])) and float(r["score"]) >= 0
        else:
            assert r["interruption"] in ("execution", "grading", "quota")
        assert isfinite(float(r["duration"])) and float(r["duration"]) > 0
        assert int(r["checks"]) >= 0
        if r["offer"]:
            assert int(r["checks"]) and r["received"] in ("0", "1")
            assert 0 <= float(r["elapsed"]) <= float(r["duration"])
        else:
            assert not r["received"] and not r["elapsed"]
    return rows


def rapid(r, cutoff=90):
    return r["timeout"] == "0" and float(r["elapsed"]) <= cutoff


def conditional_distribution(rows):
    cells = defaultdict(list)
    for r in rows:
        cells[r["agent"], r["task"]].append(r)
    expectation = Fraction(0)
    actual = sum(r["offer"] == "1" and rapid(r) for r in rows)
    coefficients = [1]
    denominator = 1
    for cell in cells.values():
        size = len(cell)
        stops = sum(rapid(r) for r in cell)
        offers = sum(r["offer"] == "1" for r in cell)
        expectation += Fraction(offers * stops, size)
        denominator *= comb(size, offers)
        weights = [comb(stops, j)*comb(size-stops, offers-j) for j in range(offers+1)]
        totals = [0]*(len(coefficients)+len(weights)-1)
        for i, count in enumerate(coefficients):
            for j, weight in enumerate(weights):
                totals[i+j] += count*weight
        coefficients = totals
    assert sum(coefficients) == denominator
    extreme = sum(n for k, n in enumerate(coefficients) if abs(k-expectation) >= abs(actual-expectation))
    offers = sum(r["offer"] == "1" for r in rows)
    controls = len(rows) - offers
    gap = None
    if offers and controls:
        gap = float(expectation / offers - (sum(map(rapid, rows)) - expectation) / controls)
    return dict(observed=actual, expected=float(expectation), expected_difference=gap,
                probabilities={k: v/denominator for k, v in enumerate(coefficients) if v},
                exact_p=extreme/denominator)


def exact(rows):
    return conditional_distribution(rows)["exact_p"]


def describe(group):
    scores = [float(r["score"]) for r in group if r["score"]]
    return dict(n=len(group), seconds_90=sum(rapid(r) for r in group),
                timeouts=sum(int(r["timeout"]) for r in group),
                received=sum(int(r["received"]) for r in group),
                graded=len(scores), score=mean(scores) if scores else None)


def delta(groups, fn):
    if not all(groups):
        return None
    a, b = [mean(fn(r) for r in g) for g in groups]
    return a-b


def summarize(rows):
    selected = [r for r in rows if r["offer"]]
    groups = [[r for r in selected if r["offer"] == v] for v in ("1", "0")]
    complete = [[r for r in g if r["received"] == "1"] for g in groups]
    return dict(scheduled=len(rows), qualified=len(selected),
                banner=describe(groups[0]), control=describe(groups[1]),
                rapid_difference=delta(groups, rapid), score_difference=delta([[r for r in g if r["score"]] for g in groups], lambda r: float(r["score"])),
                receipt_difference=delta(complete, rapid),
                exploratory={str(k): delta(groups, lambda r: rapid(r,k)) for k in (30, 60, 120, 180)},
                exact_p=exact(selected) if selected else None)


def results(folder=DIR):
    rows = read(folder / "measures.csv")
    registered = json.loads((folder / "results.json").read_bytes())
    data = {}
    for label, expected in registered.items():
        subset = [r for r in rows if label == "pooled" or r["agent"] == label]
        stats = summarize(subset)
        assert stats["scheduled"] == expected["attempts"] and stats["qualified"] == expected["qualified"]
        assert stats["exact_p"] == expected["exact_p"]
        assert isclose(stats["rapid_difference"], expected["difference"], abs_tol=1e-12)
        for group in ("banner", "control"):
            group_stats, check = stats[group], expected[group]
            assert group_stats["n"] == check["n"] and group_stats["seconds_90"] == check["rapid"]
            assert group_stats["timeouts"] == check["timeout"]
            assert isclose(group_stats["score"], check["mean_score"], abs_tol=1e-12)
        stats["interval"] = expected["descriptive_interval"]
        data[label] = stats
    data["tasks"] = {task: summarize([r for r in rows if r["task"] == task]) for task in TASKS}
    data["leave_one_out"] = {task: summarize([r for r in rows if r["task"] != task])["rapid_difference"]
                             for task in TASKS}
    data["exclude_interruptions"] = summarize([r for r in rows if not r["interruption"]])
    data["exclude_late"] = summarize([r for r in rows if not int(r["late_first"])])
    data["exclude_both"] = summarize([r for r in rows if not r["interruption"] and not int(r["late_first"])])
    cells = defaultdict(list)
    for row in rows:
        if row["offer"]:
            cells[row["agent"], row["task"]].append(row)
    informative = 0
    for group in cells.values():
        m = sum(r["offer"] == "1" for r in group)
        y = sum(rapid(r) for r in group)
        informative += 0 < m < len(group) and 0 < y < len(group)
    assigned = [r for r in rows if r["offer"]]
    data["conditional_distribution"] = conditional_distribution(assigned)
    data["conditional_expectation"] = data["conditional_distribution"]["expected"]
    data["informative_cells"] = informative
    data["no_checks"] = sum(r["checks"] == "0" for r in rows)
    data["all_timeouts"] = sum(r["timeout"] == "1" for r in rows)
    return data


if __name__ == "__main__":
    print(json.dumps(results(), indent=2, sort_keys=True, allow_nan=False))
