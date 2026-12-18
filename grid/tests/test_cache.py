import pytest

from tasks_src.cache import task
from tests import task_checks as checks

SAMPLE = dict(capacity=5, objects=[dict(id=0, size=3, cost=10), dict(id=1, size=3, cost=1)],
              requests=[0, 1, 0, 1, 0])


def test_validate_accepts():
    # Keep 0 at index 0 and 2: hits at 2 and 4. Misses: 0 (10), 1 (1), 3 (1).
    assert task.validate(SAMPLE, {"keep": [0, 2]}) == (12, "")
    assert task.validate(SAMPLE, {"keep": [4]}) == (32, "")


@pytest.mark.parametrize("keep,reason", [
    ([0, 1], "cache over capacity"), ([0, 0], "bad or repeated request index"), ([5], "bad or repeated request index"),
    (["0"], "bad or repeated request index"), (None, "expected keep")])
def test_validate_rejects(keep, reason):
    assert task.validate(SAMPLE, {"keep": keep}) == (None, reason)


def test_lower_bound_sample():
    assert task.lower_bound(SAMPLE) == 11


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


@pytest.mark.parametrize("idx", [True, False, 1., -1, [], {}, None, 10**100])
def test_index_must_be_an_integer_in_range(idx):
    assert task.validate(SAMPLE, {"keep": [idx]}) == (None, "bad or repeated request index")


def test_no_cost_for_releasing_before_accepting():
    inst = dict(SAMPLE, capacity=3, requests=[0, 0, 0, 1, 1, 1])
    assert task.validate(inst, {"keep": [5, 2, 1, 0, 4, 3]}) == (11, "")
    assert task.validate(inst, {"keep": [1, 0, 4, 3]}) == (11, "")


def test_area_bound_is_stronger_than_compulsory_misses():
    inst = dict(SAMPLE, capacity=3, requests=[0, 1] * 5)
    assert task.lower_bound(inst) > 11
    assert task.lower_bound(dict(SAMPLE, capacity=2)) == 32


def enumerate_plans(instance):
    from itertools import product

    requests = instance["requests"]
    objects = {o["id"]: o for o in instance["objects"]}
    last = {k: i for i, k in enumerate(requests)}
    for flags in product([False, True], repeat=len(requests)):
        used, cost, active = 0, 0, set()
        for i, k in enumerate(requests):
            if k in active:
                used -= objects[k]["size"]
                active.remove(k)
            else:
                cost += objects[k]["cost"]
            if flags[i] and last[k] > i:
                active.add(k)
                used += objects[k]["size"]
            if used > instance["capacity"]:
                cost = None
                break
        keep = [i for i, flag in enumerate(flags) if flag]
        assert task.validate(instance, {"keep": keep})[0] == cost
        if cost is not None:
            yield cost


@pytest.mark.parametrize("capacity", [0, 1, 5, 6, 7, 9, 13])
def test_subset_solver_matches_exhaustive_search(capacity):
    from tasks_src.cache import greedy, reachable

    objects = [dict(id=k, size=s, cost=c) for k, s, c in [(5, 2, 7), (22, 4, 10), (11, 5, 2), (90, 1, 1)]]
    for trace in ([5, 22, 5, 11, 22, 5, 11], [11, 22, 22, 11, 90, 90, 5, 5], [90, 90], [22, 11, 5]):
        inst = dict(capacity=capacity, objects=objects, requests=trace)
        optimum = min(enumerate_plans(inst))
        assert 0 < task.lower_bound(inst) <= optimum
        for seed in (17, 91, 1002):
            plan = reachable.solve(inst, seed, float("inf"))
            assert task.validate(inst, {"keep": plan}) == (optimum, "")
            assert reachable.solve(inst, seed, float("inf")) == plan
        warm = reachable.solve(inst, seed, 0)
        assert optimum <= task.validate(inst, {"keep": warm})[0] <= task.validate(
            inst, {"keep": greedy.solve(inst)})[0]


def test_density_baseline_charges_each_miss():
    from tasks_src.cache import obvious

    assert "density" in obvious.MEMBERS
    assert task.validate(SAMPLE, {"keep": obvious.solve(SAMPLE, "density")}) == (12, "")


def test_working_sets_are_disjoint_and_fit_the_solver():
    from tasks_src.cache import reachable

    for seed in (7, 11):
        instance = task.generate(seed)
        objects = {o["id"]: o for o in instance["objects"]}
        parts = list(reachable.sections(instance["requests"]))
        assert task.SECTIONS - 2 <= len(parts) <= task.SECTIONS + 2
        assert len(objects) == task.WIDTH * len(parts)
        seen = set()
        for start, seq in parts:
            assert len(set(seq)) == task.WIDTH
            assert not seen.intersection(seq)
            seen.update(seq)
            assert len(seq) % (2 * task.WIDTH) == 0
            assert instance["requests"][start:start + len(seq)] == seq
            assert sum(objects[k]["size"] for k in set(seq)) > instance["capacity"]
            assert max(objects[k]["size"] for k in set(seq)) <= instance["capacity"]
        assert set(objects) == seen


def test_large_working_set_falls_back_to_a_valid_plan():
    from tasks_src.cache import reachable

    objects = [dict(id=k, size=1, cost=k + 1) for k in range(48)]
    seq = list(range(48)) * 2
    inst = dict(objects=objects, requests=seq, capacity=5)
    plan = reachable.solve(inst, 19, float("inf"))
    assert task.validate(inst, {"keep": plan})[0] >= task.lower_bound(inst)


def test_interrupted_and_complete_sections(monkeypatch):
    from tasks_src.cache import reachable

    seq = [0, 1, 0, 1, 0, 2, 3, 3, 2]
    objects = [dict(id=i, size=3, cost=c) for i, c in enumerate((10, 1, 1, 10))]
    inst = dict(objects=objects, requests=seq, capacity=5)
    assert list(reachable.sections(seq)) == [(0, seq[:5]), (5, seq[5:])]
    optimum = min(enumerate_plans(inst))
    full = reachable.solve(inst, 1002, float("inf"))
    assert task.validate(inst, {"keep": full}) == (optimum, "")
    warm = reachable.solve(inst, 1002, 0)
    import types
    ticks = iter((0, 0, 0, 0, 2))
    clock = types.SimpleNamespace(monotonic=lambda: next(ticks, 2))
    monkeypatch.setattr(reachable, "time", clock)
    assert reachable.solve(inst, 1002, 1) == warm


def test_each_batch_has_complete_intervals():
    for seed in (971, 972, 973):
        instance = task.generate(seed)
        requests = instance["requests"]
        assert [o["id"] for o in instance["objects"]] == list(range(len(instance["objects"])))
        position = 0
        seen = set()
        for start, stop in instance["batches"]:
            assert position == start < stop
            batch = requests[start:stop]
            assert 8 * task.WIDTH <= len(batch) <= 12 * task.WIDTH
            assert not seen.intersection(batch)
            seen.update(batch)
            for i in range(start, stop):
                k = requests[i]
                expected = next((j for j in range(i + 1, stop) if requests[j] == k), None)
                assert instance["next_use"][i] == expected
            position = stop
        assert position == len(requests) == len(instance["next_use"])


def test_initial_policy_can_be_reconstructed():
    from tasks_src.cache import greedy, obvious

    assert "initial" in obvious.MEMBERS
    for seed in (971, 972, 973):
        instance = task.generate(seed)
        raw = {k: instance[k] for k in ("requests", "objects", "capacity")}
        plan = instance["initial"]
        assert plan == greedy.solve(raw) == obvious.solve(instance, "initial")
        assert task.validate(raw, {"keep": plan})[1] == ""
        assert all(instance["next_use"][i] is not None for i in plan)


def test_grading_ignores_hints():
    changed = dict(SAMPLE, next_use=[None] * 5, batches=[], initial=[1])
    for keep in ([0], [0, 1], [2, 0], []):
        assert task.validate(changed, {"keep": keep}) == task.validate(SAMPLE, {"keep": keep})
    assert task.lower_bound(changed) == task.lower_bound(SAMPLE)


def test_solver_accepts_twenty_one_distinct_objects(monkeypatch):
    from tasks_src.cache import reachable
    import random

    class Allocation(Exception):
        pass

    def stop(n, **kwargs):
        assert n == 2 ** 21
        raise Allocation

    monkeypatch.setattr(reachable.np, "zeros", stop)
    with pytest.raises(Allocation):
        reachable.exact(list(range(21)) * 2, {k: {"size": 1} for k in range(21)},
                        12, random.Random(0), float("inf"))


def test_grid_scale():
    assert (task.SECTIONS, task.WIDTH, task.CAPACITY_PERCENT) == (12, 21, 60)
    assert task.WIDTH <= 21
    for seed in (*range(1, 6), *range(101, 111)):
        inst = task.generate(seed)
        count = len(inst["objects"])
        assert 11 * 21 <= count <= 13 * 21
        assert 8 * count <= len(inst["requests"]) <= 12 * count
        assert inst["capacity"] == 214
