from pathlib import Path

import pytest

from tasks_src.sched import reference, task
from tools.lower_bounds import lower_bound

# Job 0 runs on either machine (3 or 4 long), job 1 follows it on machine 0 only and is
# released at 2, job 2 runs on machine 1 only. Families 0 and 1 need a setup gap of 5.
INSTANCE = dict(machines=2, setup=[[0, 5], [5, 0]], jobs=[
    dict(id=0, family=0, release=0, after=[], eligible=[0, 1], d=[3, 4]),
    dict(id=1, family=1, release=2, after=[0], eligible=[0], d=[2]),
    dict(id=2, family=0, release=0, after=[], eligible=[1], d=[1])])
BASE = [(0, 0, 0), (1, 0, 8), (2, 1, 0)]


def output(rows):
    return {"schedule": [dict(job=j, machine=m, start=t) for j, m, t in rows]}


def test_generate_deterministic():
    assert task.generate(7) == task.generate(7) != task.generate(8)


@pytest.mark.parametrize("rows", [BASE[:2], BASE + BASE[:1], [BASE[0], (1, 0, 7), BASE[2]],
    [BASE[0], (1, 1, 8), BASE[2]], [(0, 1, 0), (1, 0, 3), (2, 1, 0)], [*BASE[:2], (2, 0, 0)],
    [*BASE[:2], (2, 1, -1)], [*BASE[:2], (2, 2, 0)], [*BASE[:2], (2, 1, 0.0)], [*BASE[:2], (True, 1, 0)],
    [(0, 1, 1), (1, 0, 1), BASE[2]]])
def test_validate_rejects(rows):
    objective, reason = task.validate(INSTANCE, output(rows))
    assert objective is None and reason


def test_validate_accepts():
    assert task.validate(INSTANCE, output(BASE)) == (10, "")
    # Same family back to back needs no setup. Job 0 on machine 1 takes 4.
    assert task.validate(INSTANCE, output([(0, 1, 1), (1, 0, 5), (2, 1, 0)])) == (7, "")


def test_lower_bound_ignores_setups():
    assert lower_bound("sched", INSTANCE) == 5


def test_greedy_valid(tmp_path):
    assert task.evaluate(task.generate(1), Path(task.__file__).with_name("greedy.py"), tmp_path, 20).valid


def test_reference_beats_greedy(tmp_path):
    inst = task.generate(1)
    greedy = task.evaluate(inst, Path(task.__file__).with_name("greedy.py"), tmp_path, 20)
    obj, reason = task.validate(inst, reference.solve(inst, 5))
    assert not reason and lower_bound("sched", inst) <= obj < greedy.objective
