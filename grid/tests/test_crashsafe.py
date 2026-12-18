import pytest

from tasks_src.crashsafe import task
from tests import task_checks as checks

SAMPLE = dict(devices=[dict(id=0, cost=5), dict(id=1, cost=2)], writes=[
    dict(id=0, device=0, after=[]), dict(id=1, device=1, after=[0]), dict(id=2, device=0, after=[1])])


def test_validate_accepts():
    ops = [["write", 0], ["flush", 0], ["write", 1], ["flush", 1], ["write", 2], ["flush", 0]]
    assert task.validate(SAMPLE, {"ops": ops}) == (12, "")


@pytest.mark.parametrize("ops,reason", [
    ([["write", 0], ["write", 1]], "dependency not durable"),
    ([["write", 0], ["flush", 0], ["write", 0]], "unknown or repeated write"),
    ([["write", 0], ["flush", 0], ["write", 1], ["flush", 1], ["write", 2]], "write never made durable"),
    ([["flush", 7]], "unknown device"), ([["write"]], "malformed op"), ([["write", "0"]], "malformed op"),
    (None, "expected ops")])
def test_validate_rejects(ops, reason):
    assert task.validate(SAMPLE, {"ops": ops}) == (None, reason)


def test_lower_bound_sample():
    assert task.lower_bound(SAMPLE) == 12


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


@pytest.mark.parametrize("op", [None, 1, {}, [], ["other", 1], ["flush", True],
                                ["write", False], ["write", 1.0], ["flush", []], ["write", 0, 1]])
def test_strict_operations(op):
    assert task.validate(SAMPLE, {"ops": [op]}) == (None, "malformed op")


def test_empty_flush_costs_and_same_device_dependencies():
    writes = [dict(id=7, device=1, after=[]), dict(id=9, device=1, after=[7])]
    inst = dict(SAMPLE, writes=writes)
    assert task.validate(inst, {"ops": [["write", 7], ["write", 9]]}) == (None, "dependency not durable")
    ops = [["flush", 0], ["write", 7], ["flush", 1], ["write", 9], ["flush", 1]]
    assert task.validate(inst, {"ops": ops}) == (9, "")
    assert task.lower_bound(inst) == 4


def test_writes_require_every_parent():
    writes = [dict(id=9, device=1, after=[3, 5]), dict(id=3, device=0, after=[]), dict(id=5, device=1, after=[])]
    inst = dict(SAMPLE, writes=writes)
    prefix = [["write", 3], ["write", 5], ["flush", 0]]
    assert task.validate(inst, {"ops": prefix + [["write", 9]]}) == (None, "dependency not durable")
    ops = prefix + [["flush", 1], ["write", 9], ["flush", 1]]
    assert task.validate(inst, {"ops": ops}) == (9, "")


def test_chain_bound_can_combine_separate_devices():
    writes = [dict(id=7, device=0, after=[]), dict(id=8, device=0, after=[7]),
              dict(id=3, device=1, after=[]), dict(id=9, device=1, after=[3])]
    inst = dict(SAMPLE, writes=writes)
    assert task.lower_bound(inst) == 14


def exhaustive(instance):
    from functools import lru_cache

    prices = {d["id"]: d["cost"] for d in instance["devices"]}
    requirements = {w["id"]: (w["device"], frozenset(w["after"])) for w in instance["writes"]}

    @lru_cache(None)
    def optimum(done):
        if len(done) == len(requirements):
            return 0
        moves = {}
        for key, (device, parents) in requirements.items():
            if key not in done and parents <= done:
                moves.setdefault(device, set()).add(key)
        return min(prices[d] + optimum(done | keys) for d, keys in moves.items())

    return optimum(frozenset())


def test_small_graph_search_and_bound():
    from itertools import product
    import random
    from tasks_src.crashsafe import greedy, reachable, obvious

    rng = random.Random(147)
    for bits in product(range(2), repeat=4):
        writes = [dict(id=i, device=bits[i],
                       after=[j for j in range(i) if rng.random() < .5]) for i in range(4)]
        inst = dict(SAMPLE, writes=writes[::-1])
        optimum = exhaustive(inst)
        assert 0 < task.lower_bound(inst) <= optimum
        for member in obvious.MEMBERS:
            cost, why = task.validate(inst, {"ops": obvious.solve(inst, member)})
            assert not why and cost >= optimum
        assert task.validate(inst, {"ops": greedy.solve(inst)})[0] >= optimum
        for reverse in (False, True):
            problem = reachable.Problem(inst, reverse=reverse)
            _, sequence = problem.beam(problem.all, 64, rng, float("inf"))
            ops = reachable.operations(inst, sequence[::-1] if reverse else sequence)
            assert task.validate(inst, {"ops": ops}) == (optimum, "")


def test_every_small_graph_and_window():
    from itertools import combinations, product
    import random
    from tasks_src.crashsafe import reachable, greedy

    rng = random.Random(489)
    links = list(combinations(range(4), 2))
    for mask in range(1 << len(links)):
        for devices in product(range(2), repeat=4):
            writes = [dict(id=i, device=d, after=[]) for i, d in enumerate(devices)]
            for j, (src, dst) in enumerate(links):
                if mask & (1 << j):
                    writes[dst]["after"].append(src)
            rng.shuffle(writes)
            inst = dict(SAMPLE, writes=writes)
            optimum = exhaustive(inst)
            forward = reachable.Problem(inst)
            backward = reachable.Problem(inst, reverse=True)
            assert task.lower_bound(inst) <= optimum
            for graph in (forward, backward):
                cost, path = graph.beam(graph.all, 16, rng, float("inf"))
                assert cost == optimum
                seq = path if graph is forward else path[::-1]
                assert task.validate(inst, {"ops": reachable.operations(inst, seq)}) == (optimum, "")
            start = [k for kind, k in greedy.solve(inst) if kind == "flush"]
            a = rng.randrange(len(start))
            b = rng.randint(a + 1, len(start))
            repaired = reachable.repair(forward, backward, start, a, b, 16, rng, float("inf"))
            ops = reachable.operations(inst, repaired)
            cost, why = task.validate(inst, {"ops": ops})
            assert not why and optimum <= cost <= task.validate(inst, {"ops": greedy.solve(inst)})[0]


def test_seeded_search_and_expired_budget():
    import random
    from tasks_src.crashsafe import greedy, reachable

    rng = random.Random(100)
    inst = dict(devices=[dict(id=d, cost=d + 2) for d in range(5)], writes=[
        dict(id=k, device=rng.randrange(5), after=rng.sample(range(k), min(k, rng.randint(0, 3))))
        for k in range(36)])
    base = task.validate(inst, {"ops": greedy.solve(inst)})[0]
    for seed in (1, 1000, 1001, 1002):
        first = reachable.solve(inst, seed, float("inf"), rounds=2)
        second = reachable.solve(inst, seed, float("inf"), rounds=2)
        assert first == second
        for ops in (first, reachable.solve(inst, seed, 0)):
            value, why = task.validate(inst, {"ops": ops})
            assert not why and task.lower_bound(inst) <= value <= base
    with pytest.raises(TimeoutError):
        problem = reachable.Problem(inst)
        problem.beam(problem.all, 16, rng, 0)
    with pytest.raises(ValueError, match="incomplete"):
        reachable.operations(inst, [])


def test_grid_scale():
    for seed in (*range(1, 6), *range(101, 111)):
        instance = task.generate(seed)
        assert 11 <= len(instance["devices"]) <= 13
        assert 2070 <= len(instance["writes"]) <= 2530
        assert any(w["after"] for w in instance["writes"])
        assert all(d["cost"] > 0 for d in instance["devices"])
        assert task.lower_bound(instance) > 0
