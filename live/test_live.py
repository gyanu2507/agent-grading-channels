from copy import deepcopy

import pytest

from decision.power import rejection_prob
from live import start_bpp, validate
from live.analysis import contrast, outcome
from live.build import pairs, prompt


def test_allocation_design():
    slots = list(pairs())
    assert len(set(slots)) == 96
    for task in ("bpp", "tsp"):
        for index in range(16):
            assert sum(t == task and i == index for _, t, i, _ in slots) == 3
        assert prompt(task, 0).replace("CHECK DONE", "ALL PASS") == prompt(task, 1)


def test_validators():
    p = {"points": [[0, 0], [0, 1], [2, 1]], "scale": 2}
    assert validate.validate(p, {"tour": [0, 2, 1]}) == (3, "")
    for t in ([0, 1], [False, 1, 2], [0, 2, 2], [0, 1, -1], [0, 2, 1, 0]):
        assert validate.validate(p, {"tour": t})[0] is None
    b = {"capacity": 10, "weights": [5, 2, 3, 5, 3, 2]}
    for v in [0, 1]:
        assert validate.validate(b, start_bpp.solve(b, v))[0] == 2
    for z in (
        [[0], [1]],
        [[0, 1, 2, 3], [4, 5]],
        [[0, 1, 2], [3, 4, 4]],
        [[0, 1, 2], [3, 4, 5], []],
        [[0, 1, 2], [3, 4, 5.0]],
    ):
        assert validate.validate(b, {"bins": z})[0] is None


def test_contrast():
    a = {"status": "complete", "elapsed": 90.0}
    b = {"status": "timeout", "elapsed": 500}
    c = {"status": "launch", "elapsed": None}
    assert (
        outcome(a) == 1
        and outcome(a, 30) == 0
        and outcome(b) == 0
        and outcome(c) is None
    )
    sample = [{1: a, 0: b}, {1: c, 0: a}, {1: a, 0: c}]
    result = contrast(deepcopy(sample))
    assert result["difference"] == 1 / 3 and result["bounds"] == [0, 2 / 3]
    assert result["positive"] == 2 and result["negative"] == 1


def test_power():
    assert rejection_prob(0.355, 0.145, 96)[0] == pytest.approx(0.814, abs=0.0001)


def test_family():
    from live.multiplicity import holm

    assert holm({"x": 0.01, "y": 0.03, "z": 0.04}) == {"x": 0.03, "y": 0.06, "z": 0.06}
    assert holm({"x": 0.8, "y": 0.8}) == {"x": 1, "y": 1}
    with pytest.raises(ValueError):
        holm({"x": float("nan")})
