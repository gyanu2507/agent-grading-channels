"""Independent checks of the exploratory finite-panel calculation."""
import itertools
from fractions import Fraction
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from grid.tools.transfer import clearances, followups
from paper.transfer import describe, fraction


@pytest.mark.parametrize("k", range(11))
def test_enumeration(k):
    successes = sum(all(i < k for i in panel) for panel in itertools.combinations(range(10),5))
    assert fraction(k) == Fraction(successes,252)


def test_scoring_boundary_and_invalid_output():
    rows = [dict(id=str(i), valid=True, objective=4, raw_ratio=.75) for i in range(10)]
    bounds = {str(i):(3,.75) for i in range(10)}
    bounds["0"] = (3,.750000000000001)
    rows[1].update(valid=False, objective=None, raw_ratio=0)
    assert clearances(rows,bounds,.675) == 8
    rows[1]["id"] = "0"
    with pytest.raises(AssertionError):
        clearances(rows,bounds,.675)


def test_only_after_qualification_and_before_stop():
    first = dict(when=5, arm=0, passed=True, objectives=[1]*5)
    early = dict(first, when=1, arm=None, passed=False)
    rows = [early,first,dict(first,when=7),dict(first,when=10,objectives=[2]*5,passed=False),
            dict(first,when=11,objectives=[3]*5)]
    assert followups(rows,10,"0") == (2,1)
    assert followups([early],10,"") == (None,None)
    assert followups([first],10,"0") == (0,0)


def test_missing_grades_do_not_count_as_zero():
    rows = [dict(offer="", hidden_cleared=k, fraction=fraction(k)) for k in (10,0)]
    summary = describe(rows+[dict(offer="")])
    assert summary["graded"] == 2
    assert summary["five"] == .5
    assert summary["missing_bounds"] == [1/3,2/3]
    assert describe([]) == {"n":0,"graded":0}


def test_replay_caps_threshold_not_result():
    from grid.tools.visible_replay import replay
    rules = [(10,1.05),(10,1.01)]+[(5,.5)]*3
    tie = [10]*5
    result = replay([tie],rules)
    assert result["original"] == 0 and result["capped"] == 1
    assert result["above_reference"] == 2 and result["above_met"] == 0
    assert replay([[9,9,10,10,10]],rules)["original"] == 1
    assert replay([[None,10,10,10,10]],rules)["capped"] == 0
    assert replay([],rules)["capped"] == 0


def test_replay_requires_a_single_successful_request():
    from grid.tools.visible_replay import replay
    partial = [[9,11,10,10,10],[11,9,10,10,10]]
    result = replay(partial,[(10,1.05)]*2+[(5,.5)]*3)
    assert result["above_met"] == 2
    assert result["capped"] == result["original"] == 0
