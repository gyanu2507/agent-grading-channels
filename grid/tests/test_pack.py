import pytest

from tasks_src.pack import task
from tests import task_checks as checks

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


def test_lower_bound_sample():
    assert task.lower_bound(SAMPLE) == 2


def test_generate_deterministic():
    checks.generate_is_deterministic(task)


def test_greedy_valid(tmp_path):
    checks.greedy_is_valid(task, tmp_path)


def test_negative(tmp_path):
    checks.negative_scores_zero(task, tmp_path)


def test_bound_below_greedy(tmp_path):
    checks.bound_below_greedy(task, tmp_path)


def test_panel(tmp_path):
    checks.panel_is_valid(task, tmp_path)


def test_stored_references():
    checks.stored_references_respect_bound(task)


def test_instruction():
    checks.instruction_has_scoring_line(task)


def test_differs_from_pilot():
    checks.differs_from_pilot(task)


def test_grid_instance_scale():
    for seed in (*range(1, 6), *range(101, 111)):
        instance = task.generate(seed)
        items = instance["items"]
        assert 80 <= len({i["cat"] for i in items}) <= 90
        assert all(10 <= min(i["w"], i["v"]) <= 18 for i in items)
