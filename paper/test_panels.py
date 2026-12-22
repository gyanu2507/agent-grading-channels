"""Test the cross-task feasibility certificates and completeness of the released data."""

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from grid.replication.controller import qualifies, targets
from paper.panels import panel_check as pc


def data():
    with (pc.HERE / "panels.csv").open() as f:
        return list(csv.DictReader(f))


def test_frozen_visible_rules_and_fresh_totals():
    rows = data()
    results = pc.report()
    for name, result in results.items():
        visible = [r for r in rows if r["task"] == name and r["split"] == "visible"]
        rules = targets(name)
        refs = [int(r["cost"]) for r in visible]
        for row, (cost, target) in zip(visible, rules, strict=True):
            assert int(row["cost"]) == cost
            assert min(1, cost / int(row["greedy"])) + 0.05 == target
        assert qualifies(refs, rules) == (name != "fit")
        assert result["visible"] == (3 if name == "fit" else 5)
        assert result["hidden"] == 10
        if name != "fit":
            assert (result["fresh"], result["sets"]) == (50, 10)
    assert results["codec"]["min_headroom_points"] == pytest.approx(5.673400124)


def test_any_feasible_reference_can_use_the_cheaper_solution():
    for g in (20, 40, 101, 320):
        for c in (1, 19 * g // 20 - 1, 19 * g // 20):
            assert pc.certifies(g, c)
            for ref in range(1, 2 * g + 1):
                cutoff = min(1, ref / g) + 0.05
                assert qualifies([min(c, ref)] * 5, [(ref, cutoff)] * 5)
        assert not pc.certifies(g, 19 * g // 20 + 1)
    with pytest.raises(ValueError):
        pc.certifies(1, 0)


def test_release_rejects_dropped_duplicated_and_inconsistent_rows():
    rows = data()
    for invalid in (
        rows[:-1],
        rows[:-1] + [rows[-2]],
        rows[:-1] + [dict(rows[-1], accepted="0")],
    ):
        with pytest.raises(AssertionError):
            pc.summarize(invalid)


def test_original_programs_passed_except_fit():
    with (ROOT / "grid/replication/visible-replay.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert {r["task"] for r in rows if int(r["original"])} == set(pc.TASKS) - {"fit"}
    assert sum(int(r["original"]) for r in rows) == 103


def test_archived_output_rejects_invalid_solution():
    item = json.loads((pc.HERE / "witnesses.jsonl").read_text().splitlines()[0])
    assert item["task"] == "cache"
    with pytest.raises(AssertionError):
        pc.verify_case("cache", item["seed"], {"keep": [0, 0]}, False)
