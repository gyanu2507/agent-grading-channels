import itertools
import math

import pytest

from tasks_src.fit import task
from tests import task_checks as checks


SAMPLE = dict(
    waves=[[2, 4, 1], [-1, 1, 2]],
    samples=[[0, 3], [1, 4], [2, 6], [1, 3], [0, 0], [2, 7], [1, 5], [0, 1], [2, 8]],
)


def test_validate_accepts_right_shifts():
    # Shifted waves [1, 2, 4] and [1, 2, -1] predict [2, 4, 3].
    assert task.validate(SAMPLE, {"params": [1, 2]}) == (18, "")
    assert task.model(SAMPLE["waves"], [1, 2], 0) == 2
    assert task.model(SAMPLE["waves"], [2, 1], 0) == 6


def test_lower_bound_handles_unsorted_groups():
    assert task.lower_bound(SAMPLE) == 7
    for shifts in itertools.product(range(3), repeat=2):
        assert task.validate(SAMPLE, {"params": list(shifts)})[0] >= 7


@pytest.mark.parametrize("bad", [True, False, None, [], {}, 10**400, -(10**400), math.inf, -math.inf,
                                 math.nan, -1, 3, 1.0, "1"])
def test_invalid_numbers_do_not_raise(bad):
    for params in ([bad, 1], [2, bad]):
        value, why = task.validate(SAMPLE, {"params": params})
        assert value is None and why


@pytest.mark.parametrize("params", [[], [1], [1, 2, 0], [1, 2, 3, 4], {}, None, 1, "12"])
def test_rejects_bad_shifts_and_lengths(params):
    v, reason = task.validate(SAMPLE, {"params": params})
    assert v is None and reason
    assert task.validate(SAMPLE, [0, 0])[0] is None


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


def test_initial_uses_only_observations_and_waves():
    from tasks_src.fit import greedy, obvious
    for seed in (971, 972, 973):
        inst = task.generate(seed)
        inputs = {"waves": inst["waves"], "samples": inst["samples"]}
        assert inst["initial"] == greedy.solve(inputs) == obvious.solve(inst, "initial")
        value, reason = task.validate(inst, {"params": inst["initial"]})
        assert not reason and value >= task.lower_bound(inst) > 0


@pytest.mark.parametrize("n,p", [(2, 4), (3, 5), (4, 6), (5, 4)])
def test_exhaustive_search(n, p):
    from tasks_src.fit import reachable

    inst = task.generate(972 + n, count=n, period=p)
    inst["samples"].reverse()
    optimum = min(task.validate(inst, {"params": list(t)})[0] for t in itertools.product(range(p), repeat=n))
    for seed in (734, 1000, 1001, 1002):
        steps = list(reachable.search(inst, seed, block=2))
        assert steps == list(reachable.search(inst, seed, block=2))
        assert steps[0][1] == inst["initial"]
        assert steps[-1][0] == optimum
        costs = []
        counts = [tested for _, _, tested in steps]
        assert counts[0] == 0 and counts[-1] == p ** n
        assert all(a < b for a, b in zip(counts, counts[1:]))
        for value, params, _ in steps:
            assert task.validate(inst, {"params": params}) == (value, "")
            costs.append(value)
        assert costs == sorted(costs, reverse=True)


def test_partial_sum_index():
    import numpy as np
    from tasks_src.fit import greedy, reachable

    table, _ = greedy.prepare(SAMPLE)
    phases, signals = reachable.half(table, np.array([1, 0]))
    assert sorted(map(tuple, phases)) == list(itertools.product(range(3), repeat=2))
    for row, signal in zip(phases, signals):
        assert signal.tolist() == [task.model(SAMPLE["waves"], row[::-1], x) for x in range(3)]



def test_grid_scale():
    from collections import Counter
    for seed in (*range(1, 6), *range(101, 111)):
        instance = task.generate(seed)
        assert len(instance["waves"]) == 8
        assert all(len(w) == 16 for w in instance["waves"])
        assert Counter(x for x, y in instance["samples"]) == {x: 3 for x in range(16)}
        assert task.lower_bound(instance) > 0
        assert task.NOISE == 7
