"""Checks for the fresh fitting sample and the exploratory post-reply endpoint."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from grid.tools.post_reply import align, sol_text
from paper.feasibility import check, summary


def test_frozen_and_fresh():
    results = summary.report()
    fitting = results["fitting"]
    assert [r["minimum"] for r in fitting["original"]] == list(check.ORIGINAL)
    assert [r["max_passing_cost"] for r in fitting["original"]] == [
        285,
        444,
        302,
        304,
        266,
    ]
    assert fitting["histogram"] == {0: 63, 1: 35, 2: 1, 3: 1}
    assert fitting["blocked"] == 37 and fitting["impossible"] == 40
    assert fitting["greedy_optimal"] == 11
    assert fitting["interval"] == pytest.approx([0.2818236053, 0.4677947042])
    assert results["actions"]["rapid"] == {
        "n": 77,
        "none": 63,
        "later": 12,
        "unknown": 2,
    }
    assert results["actions"]["no_call_bounds"] == pytest.approx(
        [32 / 49 - 36 / 54, 33 / 49 - 32 / 54]
    )


def test_weaker_margins_and_equality():
    results = summary.report()["fitting"]["margin_points"]
    assert [(v["inputs"], v["panels"]) for v in results.values()] == [
        (11, 11),
        (13, 12),
        (18, 16),
        (22, 20),
        (31, 28),
        (40, 37),
    ]
    tied = {
        "greedy_cost": 100,
        "verified_cost": 100,
        "full_search": 1,
        "second_search": 1,
    }
    boundary = {
        "greedy_cost": 100,
        "verified_cost": 95,
        "full_search": 0,
        "second_search": 0,
    }
    assert summary.margin_sensitivity([boundary] * 5)["5"]["inputs"] == 0
    with pytest.raises(AssertionError):
        summary.margin_sensitivity([dict(tied, second_search=0)] * 5)


def test_truncated_or_uncertified_inputs_rejected():
    rows = summary.read(summary.HERE / "fitting.csv")
    with pytest.raises(AssertionError):
        summary.feasibility(rows[:-1])
    rows[2]["full_search"] = "0"
    with pytest.raises(AssertionError):
        summary.feasibility(rows)


def test_qualification_is_the_anchor_not_the_last_result():
    valid = "\n".join(f"instance v{i}: VALID" for i in range(1, 6))
    invalid = valid.replace("v2: VALID", "v2: INVALID (missing)")
    a = {"passed": False, "objectives": [1, None, 1, 1, 1]}
    b = {"passed": True, "objectives": [1] * 5}
    stream = [
        ("output", invalid),
        ("start", "exec"),
        ("output", valid),
        ("start", "wait"),
        ("output", valid),
    ]
    assert align(stream, [a, b, b]) == 1
    assert align(stream[:3], [a, b]) == 0
    assert align(stream, [a, b]) is None
    assert align(stream, [b, b, b]) is None
    assert align([("output", valid + "\nALL PASS")], [b]) == 0
    assert align([("output", "ALL PASS")], [b]) is None


def test_multiple_text_blocks():
    assert list(sol_text([{"text": '{"output": "a"}'}, {"text": "b"}])) == ["a", "b"]


def test_small_examples_use_true_loss():
    for i, best in enumerate(check.ORIGINAL, 1):
        record = check.generate(i)
        g = check.score(record, record["initial"])
        assert g >= best
        assert (20 * best > 19 * g) == (i in {3, 4})
