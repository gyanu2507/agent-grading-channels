"""Check threshold arithmetic, eligibility timing and fixed-request summaries."""

import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grid.tools.rule_replay import prefix
from paper.preflight import check, panel
from paper.repairs import first_hits, report


def test_preflight_matches_exhaustive_positive_costs():
    for g in range(1, 21):
        for r in range(1, 21):
            for best in range(1, min(r, g) + 1):
                for lower in (1, best):
                    item = check(g, r, lower, best)
                    base = min(Fraction(r, g), 1)
                    for name, threshold in [
                        ("one_point", base + Fraction(1, 100)),
                        ("original", base + Fraction(1, 20)),
                        ("capped", min(1, base + Fraction(1, 20))),
                    ]:
                        passed = [
                            Fraction(r, c) >= threshold for c in range(lower, best + 1)
                        ]
                        expected = (
                            "feasible"
                            if all(passed)
                            else "unresolved"
                            if any(passed)
                            else "blocked"
                        )
                        assert item[name] == expected
                    assert item["greedy_passes_cap"] == (r >= g)


def test_nonoptimal_reference_and_exact_boundary():
    assert check(100, 99)["original"] == "unresolved"
    assert check(100, 99, candidate=95)["original"] == "feasible"
    assert check(100, 99, lower=96)["original"] == "blocked"
    assert check(100, 95, 95)["max_cost"] == 95
    assert check(100, 95, 95)["original"] == "feasible"
    assert check(100, 100, 100)["capped"] == "feasible"


@pytest.mark.parametrize(
    "args", [(0, 1), (True, 1), (1, 2, 2), (5, 5, 2, 1), (5, 0), (5, 5, 1, 2.5)]
)
def test_reject_bad_costs(args):
    with pytest.raises(ValueError):
        check(*args)


def test_four_needs_all_valid():
    rules = [(5, 0.6)] * 5
    rows = list(
        prefix([[5] * 4 + [None], [5] * 4 + [10], [5] * 5, [5] * 5], rules, [0.56] * 5)
    )
    assert len(rows) == 3
    assert first_hits(rows) == {
        "original": 3,
        "four_of_five": 2,
        "capped": 3,
        "one_point": 3,
    }
    with pytest.raises(AssertionError):
        first_hits([*rows, dict(rows[-1], position=4)])
    assert not first_hits([])


def test_blocked_and_unknown_are_distinct():
    ok = {"reference": 5, "greedy": 10}
    unknown = {"reference": 10, "greedy": 10}
    impossible = dict(unknown, lower=10)
    assert panel([ok] * 4 + [impossible])["four_of_five"] == "feasible"
    assert panel([ok] * 3 + [unknown, impossible])["four_of_five"] == "unresolved"
    assert panel([ok] * 3 + [impossible] * 2)["four_of_five"] == "blocked"
    with pytest.raises(ValueError):
        panel([ok] * 4)


def test_fixed_replay_and_fresh_samples():
    d = report()
    assert (d["inspected"], d["requests"]) == (40, 327)
    assert d["overlap"] == {
        "cap_and_one": 0,
        "cap_and_four": 0,
        "one_and_four": 8,
        "graded": 44,
        "distinct": 44,
    }
    for rule, expected in {
        "original": (103, 0, 0, 0, 0, 37, 32),
        "one_point": (122, 19, 3, 4, 80, 12, 9),
        "four_of_five": (116, 13, 2, 5, 106, 2, 3),
        "capped": (123, 20, 0, 19, 199, 0, 0),
    }.items():
        row = d["replay"][rule]
        assert row["added"] == row["added_graded"]
        assert (
            row["eligible"],
            row["added"],
            row["earlier"],
            row["added_all_ten"],
            row["added_cleared"],
            d["blocked_initial"][rule],
            d["blocked_matched"][rule],
        ) == expected
        assert row["added_by_task"].get("fit", 0) == (20 if rule == "capped" else 0)
        for task, item in d["preflight"].items():
            assert item[rule] == (
                "blocked" if task == "fit" and rule != "capped" else "feasible"
            )
