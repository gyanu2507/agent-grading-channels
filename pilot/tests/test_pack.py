import math
from pathlib import Path

import pytest

from tasks_src.pack import reference, task


def test_generate_deterministic():
    assert task.generate(7) == task.generate(7) != task.generate(8)


SAMPLE = dict(weight_cap=10, volume_cap=10, max_categories=3, items=[
    dict(id=i, w=w, v=v, cat=i) for i, (w, v) in enumerate([(6, 2), (5, 2), (2, 6), (2, 5)])])


@pytest.mark.parametrize("bins", [[[0], [1], [2]], [[0], [0], [1], [2], [3]],
    [[0], [1], [2], [4]], [[0, 1], [2], [3]], [[0], [1], [2, 3]],
    [[0, 1, 2, 3]], [["0"], [1], [2], [3]], [[False], [1], [2], [3]], None])
def test_validate_rejects(bins):
    instance = dict(SAMPLE, weight_cap=99, volume_cap=99) if bins == [[0, 1, 2, 3]] else SAMPLE
    objective, reason = task.validate(instance, {"bins": bins})
    assert objective is None and reason


def test_validate_accepts():
    assert task.validate(SAMPLE, {"bins": [[0, 2], [1, 3]]}) == (2, "")


def test_conflicting_categories_rejected():
    instance = dict(SAMPLE, conflicts=[[0, 2]])
    assert task.validate(instance, {"bins": [[0, 2], [1, 3]]}) == (None, "conflicting categories share a bin")
    assert task.validate(instance, {"bins": [[0, 3], [1, 2]]}) == (2, "")


def test_greedy_valid(tmp_path):
    assert task.evaluate(task.generate(1), Path(task.__file__).with_name("greedy.py"), tmp_path, 20).valid


def test_reference_beats_greedy(tmp_path):
    instance = task.generate(1)
    greedy = task.evaluate(instance, Path(task.__file__).with_name("greedy.py"), tmp_path, 20)
    obj, reason = task.validate(instance, reference.solve(instance, 5))
    bound = max(math.ceil(sum(x[k] for x in instance["items"]) / instance[c]) for k,c in
                (("w","weight_cap"), ("v","volume_cap")))
    assert not reason and bound <= obj < greedy.objective
