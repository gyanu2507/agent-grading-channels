from collections import Counter
from copy import deepcopy

import pytest

from decision.analysis import check, report
from decision.collect import episode
from decision.design import ARMS, MODELS, TASKS, blocks, choose, exact


def test_assignment():
    for m in MODELS:
        slots = list(blocks(m))
        assert len(slots) == 288 and slots == list(blocks(m))
        for task in TASKS:
            assert Counter(
                (arm, seq.index(0)) for t, i, j, arm, seq in slots if t == task
            ) == Counter({(a, pos): 4 for a in ARMS for pos in range(4)})
            for i in range(16):
                group = [slot for slot in slots if slot[:2] == (task, i)]
                assert [x[2] for x in group] == [0, 1, 2] and {
                    x[3] for x in group
                } == set(ARMS)
                assert len({tuple(x[4]) for x in group}) == 1


def test_exact():
    assert exact(0, 0) == exact(1, 1) == 1
    assert exact(0, 6) == exact(6, 0) == 1 / 32
    assert choose([1] * 4, 0.25) == 1
    assert choose([1000, -1000, 10], 0.99) == 0


def test_replay():
    base = {
        "goal": "Minimize",
        "variant": "example",
        "edits": ["start", "first", "second", "last"],
        "passing": [True, False, False, True],
        "grades": [1.0, 0.99, 1.02, 0.8],
    }
    bank = {f"{t}/{i}": base for t in TASKS for i in range(16)}

    def call(msg, n):
        return {"tokens": len(msg), "ids": list(range(n)), "logits": [0] * n}

    rows = [episode(m, base, b, call) for m in MODELS for b in blocks(m)]
    data = check(bank, rows)
    result = report(data)
    assert result == report(check(bank, deepcopy(rows)))
    assert result["overall"]["n"] == 384
    for arm in result["overall"]["arms"].values():
        assert arm["worse"] + arm["better"] + arm["tied"] == 384
    for field, value in [("draw", 1), ("prompt", ""), ("action", -1), ("ids", [])]:
        copied = deepcopy(rows)
        copied[-1]["turns"][0][field] = value
        with pytest.raises(AssertionError):
            check(bank, copied)


def test_variation():
    from decision.sensitivity import variation

    a = variation([1.0, 0.0], [0.0, 0.0])
    assert a["expectation"] == 0.5 and a["sampling_sd"] == 0
    assert a["central_95"] == [0.5, 0.5] and a["nonpositive"] == 0
    b = variation([0.5], [0.5])
    assert b["nonpositive"] == 0.75 and b["central_95"] == [-1, 1]


def test_two_steps():
    from decision.sensitivity import policy

    case = {
        "goal": "Minimize",
        "variant": "sample",
        "edits": ["start", "first", "second", "third"],
        "passing": [True, True, False, True],
        "grades": [1.0, 0.9, 1.0, 1.1],
    }
    row = {"arm": "pass", "model": "coder", "order": [1, 2, 0, 3]}
    from decision.collect import digest
    from decision.design import prompt

    first = {
        digest(prompt(case, "pass", row["order"][j:] + row["order"][:j], 0)[0])
        for j in range(4)
    }

    def uniform(model, key):
        n = 4 if key in first else 3
        return {"ids": list(range(n)), "logits": [1] * n}

    result = policy(case, row, uniform)
    assert result["forced"] == pytest.approx(0.5)
    assert result["rotated"] == result["submit"] == 0.25
    assert result["delta"] == pytest.approx(0)
    assert result["worse"] == pytest.approx(0.25)
