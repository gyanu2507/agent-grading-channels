import pytest

from tasks_src.route import task
from tests import task_checks as checks

SAMPLE = dict(depot=dict(x=0, y=0), capacity=10, close=100, customers=[
    dict(id=1, x=3, y=4, demand=5, service=1, window=[0, 90]),
    dict(id=2, x=6, y=8, demand=5, service=1, window=[20, 30]),
    dict(id=3, x=0, y=10, demand=4, service=1, window=[0, 90])])


def test_validate_accepts_and_waits():
    # 0 -> 1 (5), wait to 20 at 2 (5 more), back 10; 0 -> 3 -> 0 is 20.
    assert task.validate(SAMPLE, {"routes": [[1, 2], [3]]}) == (40, "")


@pytest.mark.parametrize("routes,reason", [
    ([[1, 2, 3]], "capacity exceeded"), ([[2, 1], [3]], "late arrival"), ([[1], [3]], "missing customer"),
    ([[1, 1], [2, 3]], "unknown or repeated customer"), ([[1], [], [2, 3]], "empty or malformed route"),
    ([[1, "2"], [3]], "unknown or repeated customer"), (None, "expected routes")])
def test_validate_rejects(routes, reason):
    sample = dict(SAMPLE, customers=[dict(c, window=[0, 90]) for c in SAMPLE["customers"]]) if reason == "capacity exceeded" else SAMPLE
    if reason == "late arrival":
        sample = dict(SAMPLE, customers=[dict(SAMPLE["customers"][0], window=[0, 8])] + SAMPLE["customers"][1:])
    assert task.validate(sample, {"routes": routes}) == (None, reason)


def test_closing_time():
    sample = dict(SAMPLE, close=21)
    assert task.validate(sample, {"routes": [[1, 2], [3]]}) == (None, "back after closing")


def test_lower_bound_sample():
    assert task.lower_bound(SAMPLE) <= 40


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


@pytest.mark.parametrize("bad", [True, 1.0, None, -1, 999, {}, []])
def test_customer_ids_are_strict_integers(bad):
    assert task.validate(SAMPLE, {"routes": [[bad, 2], [3]]}) == (None, "unknown or repeated customer")


def test_window_and_return_boundaries():
    single = dict(SAMPLE, customers=[dict(SAMPLE["customers"][0], window=[9, 9])], close=15)
    assert task.validate(single, {"routes": [[1]]}) == (10, "")
    assert task.validate(dict(single, close=14), {"routes": [[1]]}) == (None, "back after closing")
    assert task.distance((0, 0), (2, 2)) == 3


def test_bound_for_every_small_plan():
    from itertools import permutations, product

    for coords in (((1, 1), (2, 2), (3, 3)), ((3, 4), (3, 4), (50, 50)), ((0, 0), (3, 4), (3, 5))):
        customers = [dict(c, x=x, y=y, window=[0, 1000])
                     for c, (x, y) in zip(SAMPLE["customers"], coords)]
        inst = dict(SAMPLE, customers=customers, close=1000)
        lower = task.lower_bound(inst)
        assert lower > 0
        for a, b, c in permutations((1, 2, 3)):
            for ab, bc in product((True, False), repeat=2):
                plan = [[a]]
                for cut, key in [(ab, b), (bc, c)]:
                    if cut:
                        plan.append([])
                    plan[-1].append(key)
                cost, reason = task.validate(inst, {"routes": plan})
                if reason:
                    assert reason == "capacity exceeded"
                else:
                    assert lower <= cost


def test_capacity_forces_depot_returns():
    inst = dict(SAMPLE, customers=[dict(c, x=10, y=0, window=[0, 90]) for c in SAMPLE["customers"]])
    assert task.validate(inst, {"routes": [[1, 2], [3]]}) == (40, "")
    assert task.lower_bound(inst) >= 20


def test_rounding_can_shorten_a_detour():
    points = [(1, 1), (2, 2), (1, 1)]
    customers = [dict(c, x=x, y=y, demand=d, window=[0, 90])
                 for c, (x, y), d in zip(SAMPLE["customers"], points, (1, 98, 1))]
    inst = dict(SAMPLE, customers=customers, capacity=100)
    assert task.validate(inst, {"routes": [[1, 2, 3]]}) == (4, "")
    assert task.lower_bound(inst) <= 4


def test_combine_routes(monkeypatch):
    import sys
    import time
    from tasks_src.route import common
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setitem(sys.modules, "common", common)
    from tasks_src.route import greedy
    monkeypatch.setitem(sys.modules, "greedy", greedy)
    from tasks_src.route.reachable import combine
    pool = {frozenset(r): (cost, r) for r, cost in [
        ((1,), 10), ((2,), 20), ((3,), 20), ((1, 2), 20), ((2, 3), 26)
    ]}
    warm = [[1], [2], [3]]
    result = combine([1, 2, 3], pool, warm, time.monotonic() + 2)
    assert task.validate(SAMPLE, {"routes": result}) == (36, "")
    assert combine([1, 2, 3], pool, warm, time.monotonic() - 1) == warm


def test_simultaneous_bookings_force_separate_trips():
    stops = [dict(c, x=10, y=0, demand=1, window=[20, 24], service=5) for c in SAMPLE["customers"]]
    inst = dict(SAMPLE, customers=stops)
    assert task.lower_bound(inst) == 60
    assert task.validate(inst, {"routes": [[1], [2], [3]]}) == (60, "")
    stops[1]["window"][1] = 30
    assert task.validate(inst, {"routes": [[1, 2], [3]]}) == (40, "")
    assert task.lower_bound(inst) <= 40


def test_booking_search_matches_exhaustive_routes(monkeypatch):
    import random
    import sys
    import time
    from itertools import permutations
    from tasks_src.route import common

    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setitem(sys.modules, "common", common)
    from tasks_src.route import greedy
    monkeypatch.setitem(sys.modules, "greedy", greedy)
    from tasks_src.route.reachable import enumerate_routes, polish

    depot = (0, 0)
    stops = [dict(id=i, x=x, y=0, window=[t, t + 2], service=4, demand=d)
             for i, (x, t, d) in enumerate([(1, 20, 2), (9, 20, 1), (2, 26, 2),
                                            (4, 34, 1), (4, 40, 1), (6, 40, 2)], 1)]
    inst = dict(SAMPLE, customers=stops, capacity=5)
    customers = {c["id"]: c for c in stops}
    singles = [[k] for k in customers]
    costs = {}
    for size in range(1, len(stops) + 1):
        for path in permutations(customers, size):
            rest = [[k] for k in customers if k not in path]
            cost, why = task.validate(inst, {"routes": [list(path), *rest]})
            if not why:
                costs[path] = cost - sum(2 * customers[k]["x"] for k, in rest)
    table, values, ends = enumerate_routes(inst, depot, customers, time.monotonic() + 5)
    assert len(table) == len(costs) == ends[-1]
    assert {tuple(k for k in row if k): value for row, value in zip(table, values)} == costs
    for seed in (734, 1000, 1001):
        plans = [polish(inst, depot, customers, singles, time.monotonic() + 5, random.Random(seed))
                 for _ in range(2)]
        assert plans[0] == plans[1]
        cost, why = task.validate(inst, {"routes": plans[0]})
        assert not why and task.lower_bound(inst) <= cost < sum(costs[k,] for k in customers)


def test_grid_scale():
    for seed in (*range(1, 6), *range(101, 111)):
        instance = task.generate(seed)
        assert 460 <= len(instance["customers"]) <= 500
        assert instance["capacity"] == 35
        starts = sorted(set(c["window"][0] for c in instance["customers"]))
        assert starts == [1150 + 360 * i for i in range(4)]
        assert min(c["service"] for c in instance["customers"]) > max(
            c["window"][1] - c["window"][0] for c in instance["customers"])
        singles = [[c["id"]] for c in instance["customers"]]
        cost, why = task.validate(instance, {"routes": singles})
        assert not why and cost >= task.lower_bound(instance) > 0
