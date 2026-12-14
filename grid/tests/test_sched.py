import pytest

from tasks_src.sched import task
from tests import task_checks as checks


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


def tiny():
    return dict(
        machines=2,
        setup=[[0, 4], [7, 0]],
        jobs=[
            dict(id=1, release=3, family=0, after=[], eligible=[0, 1], d=[10, 5]),
            dict(id=2, release=0, family=1, after=[1], eligible=[1], d=[6]),
            dict(id=3, release=0, family=0, after=[], eligible=[0], d=[5]),
        ],
    )


def rows():
    return [
        dict(job=1, machine=1, start=3),
        dict(job=2, machine=1, start=12),
        dict(job=3, machine=0, start=0),
    ]


def test_schedule_boundary():
    inst = tiny()
    assert task.validate(inst, {"schedule": rows()[::-1]}) == (18, "")
    assert task.lower_bound(inst) == 14
    solution = rows()
    solution[0].update(machine=0, start=5)
    solution[1]["start"] = 15
    assert task.validate(inst, {"schedule": solution}) == (21, "")


@pytest.mark.parametrize(
    ("i", "fields", "error"),
    [
        (0, {"start": 2}, "release"),
        (1, {"start": 11}, "setup"),
        (1, {"start": 7}, "overlap"),
        (2, {"job": 1}, "invalid job"),
        (2, {"job": 10}, "invalid job"),
        (2, {"machine": 1}, "ineligible"),
        (2, {"machine": -1}, "invalid job"),
        (2, {"machine": 2}, "invalid job"),
        (2, {"start": -1}, "invalid job"),
        (2, {"start": False}, "integer"),
        (1, {"machine": True}, "integer"),
        (1, {"job": 2.0}, "integer"),
    ],
)
def test_invalid_schedule(i, fields, error):
    solution = rows()
    solution[i].update(fields)
    cost, why = task.validate(tiny(), dict(schedule=solution))
    assert cost is None and error in why


def test_precedence_across_machines():
    solution = rows()
    solution[0].update(machine=0, start=5)
    assert task.validate(tiny(), dict(schedule=solution)) == (None, "precedence violation")


def test_reject_missing_jobs():
    for data in [None, {}, dict(schedule=None), dict(schedule=rows()[:2]), dict(schedule=[{}] * 3)]:
        objective, why = task.validate(tiny(), data)
        assert objective is None and why


def test_grid_job_counts():
    for seed in (*range(1,6), *range(101,111)):
        instance = task.generate(seed)
        assert 125 <= len(instance["jobs"]) <= 145
        assert all(p < job["id"] for job in instance["jobs"] for p in job["after"])
