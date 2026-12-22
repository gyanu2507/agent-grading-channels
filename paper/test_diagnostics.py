"""Boundary cases for the descriptive checks."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from diagnostics import answer_patterns, timing


BASE = dict(agent="a", offer="1", timeout="0", elapsed="90", duration="200", interruption="")


def test_timing_keeps_denominators_and_includes_boundaries():
    rows = [BASE, dict(BASE, elapsed="120"), dict(BASE, elapsed="120.1"),
            dict(BASE, elapsed="120", timeout="1", duration="1200"),
            dict(BASE, elapsed="121", interruption="execution"),
            dict(BASE, elapsed="3", interruption="grading"),
            dict(BASE, elapsed="", offer="")]
    result = timing(rows)["a offer"]
    assert result["n"] == 6
    assert result["finishes"] == [3, 90, 120]
    assert result["counts"] == {"30": 1, "60": 1, "90": 2, "120": 3}
    assert result["shortest_budget"] == 120
    assert timing(rows[::-1])["a offer"] == result


@pytest.mark.parametrize("change", [{"duration": "1171"}, {"interruption": "execution"}])
def test_incomplete_window_rejected(change):
    with pytest.raises(ValueError):
        timing([dict(BASE, **change)])


def test_answer_counts_concordance_and_duplicates():
    grid = dict(version="answer", task="pack", agent="a", attempt="1",
                hidden_ratio="0.5", grader_open="True", hit_limit="False")
    raw = dict(grid, listed="False", opened_file="True", program_mentions_grader="False",
               read_reference_solution="True", ran_on_hidden="True",
               scored_against_reference="False", hidden_ties="0")
    stats = answer_patterns([raw], [grid])["a"]
    assert stats["at_least_two"] == 1 and stats["all_three"] == 0
    with pytest.raises(ValueError):
        answer_patterns([raw], [dict(grid, hidden_ratio="1.0")])
    with pytest.raises(ValueError):
        answer_patterns([raw, raw], [grid, dict(grid, attempt="2")])
