import json
import math
from pathlib import Path

from . import field, mbpp, mle

HERE = Path(__file__).resolve().parent


def test_screen_requires_explicit_equalities():
    cases = [
        "assert f('x') == 1",
        "assert f('x') == True",
        "assert f('x') == 0",
        "assert f(x) == 2",
        "assert f('x') != 1",
        "assert g('x') == 3",
    ]
    assert mbpp.conflicts(cases) == (4, 1, 1)
    assert mbpp.conflicts(cases[:2]) == (2, 1, 0)
    assert mbpp.literal_case("assert f(g()) == 0") is None
    assert mbpp.literal_case("assert x == 1") is None


def test_order_and_equality():
    assert mle.color_intervals(1, 1, 1, False) == (True, True)
    assert mle.color_intervals(0, 1, 1, True) == (False, True)
    for lower in [True, False]:
        assert mle.mark(2, 2, lower)
        assert not mle.mark(2, 2, lower, True)
        assert mle.mark(1, 2, lower) == lower
        assert mle.mark(3, 2, lower) != lower
        assert not any(mle.mark(s, 2, lower) for s in (None, math.inf, math.nan))


def test_monotonicity_forbids_swapping_a_fixed_count():
    scores = [0, 1, 2, 2, 3]
    for lower in [True, False]:
        for target in scores:
            inclusive = {s for s in scores if mle.mark(s, target, lower)}
            strict = {s for s in scores if mle.mark(s, target, lower, True)}
            assert strict < inclusive


def test_exact_release_and_control_reconciliation():
    actual = field.analyze()
    assert actual == json.loads((HERE / "field.json").read_text())
    assert actual["inventory"]["records"] == 579
    assert actual["control_summaries_removed"] == 12
    assert actual["screens"]["stated_ceiling_too_high"]["tasks"] == 2


def test_control_copies_and_ungraded():
    rows = [
        {
            "role": "oracle",
            "task": "x",
            "task_checksum": "v",
            "reward": r,
            "n_rewards": str(int(bool(r))),
            "exception": "",
        }
        for r in ["0.0", "0.0", "1.0", ""]
    ]
    summary, counts = field.controls(rows, "oracle")
    assert summary["unexpected_rows"] == 2
    assert (
        summary["affected_tasks"]
        == summary["affected_task_checksums"]
        == summary["mixed_task_checksums"]
        == 1
    )
    assert counts == {"x": (2, 3)}


def test_archived_medal_sensitivity():
    data = json.loads((HERE / "mle.json").read_text())
    checks = data["archive"]
    scores = data["record_sensitivity"]
    unique = data["unique_pair_sensitivity"]
    assert (
        checks["records"]
        == checks["finite"] + checks["null_score"] + checks["nonfinite_score"]
    )
    assert (
        checks["any_medal_changed"] == 0
        and checks["any_medal_stored"] == scores["inclusive"]
    )
    assert (
        scores["inclusive"] - scores["strict"]
        == sum(data["ties_by_competition"].values())
        == 98
    )
    assert unique["inclusive"] - unique["strict"] == 2
    assert checks["above_median_changed"] == checks["changed_at_equal_medians"] == 23


def test_archived_reference_counts():
    data = json.loads((HERE / "mbpp.json").read_text())
    total = 0
    for fieldname, n in [("original", 500), ("edited", 257)]:
        block = data[fieldname]
        assert block["summary"]["tasks"] == n
        assert sum(block["batch"].values()) == 2 * n
        assert sum(block["isolated"].values()) == 2 * block["summary"]["tests"]
        total += 2 * n
    assert data["jobs"] == total
    assert data["paired"]["tasks"] == 257
