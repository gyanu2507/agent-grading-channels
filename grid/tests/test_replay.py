from itertools import combinations
import random

import pytest

from tasks_src.replay import greedy, obvious, task
from tests import task_checks as checks


def log(balances, *entries):
    return dict(balances=balances, transfers=[
        dict(id=i, src=a, dst=b, amount=value) for i, (a, b, value) in enumerate(entries)])


SAMPLE = log([5, 0], (0, 1, 4), (1, 0, 4), (0, 1, 6), (0, 1, 3))


def test_validate_counts_edits():
    assert task.validate(SAMPLE, {"drop": [2]}) == (1, "")
    assert task.validate(SAMPLE, {"drop": [3, 2]}) == (2, "")
    assert task.validate(SAMPLE, {"drop": [0, 1, 2, 3]}) == (4, "")


@pytest.mark.parametrize("drop,reason", [
    ([0], "negative balance"), ([2, 2], "unknown or repeated transfer"), ([9], "unknown or repeated transfer"),
    (["2"], "unknown or repeated transfer"), (None, "expected drop")])
def test_validate_rejects(drop, reason):
    assert task.validate(SAMPLE, {"drop": drop}) == (None, reason)


@pytest.mark.parametrize("bad", [True, 2.0, None, -1, [], {}])
def test_id_type(bad):
    assert task.validate(SAMPLE, {"drop": [bad]}) == (None, "unknown or repeated transfer")


def test_nothing_dropped_is_not_scored():
    assert task.validate(dict(SAMPLE, balances=[99, 0]), {"drop": []}) == (None, "nothing dropped")


def test_later_credit_cannot_fix_an_earlier_deficit():
    instance = log([0, 3], (0, 1, 3), (1, 0, 3))
    assert task.validate(instance, {"drop": []}) == (None, "negative balance")
    assert task.validate(instance, {"drop": [0]}) == (1, "")


def test_forced_cascade():
    instance = log([3, 1, 2], (0, 1, 5), (1, 2, 4), (2, 0, 3))
    assert task.lower_bound(instance) == 3
    assert task.validate(instance, {"drop": [0, 1, 2]}) == (3, "")


def test_lower_bound_preserves_all_possible_credits():
    instance = log([4, 0, 0], (0, 1, 3), (0, 2, 4), (2, 1, 4))
    assert task.lower_bound(instance) == 1
    assert task.validate(instance, {"drop": [0]}) == (1, "")


def test_lower_bound_uses_all_prefixes():
    instance = log([4, 10], (0, 1, 4), (0, 1, 2), (1, 0, 10), (0, 1, 14))
    assert task.lower_bound(instance) == 2
    assert task.validate(instance, {"drop": [1, 3]}) == (2, "")


def exhaustive(instance):
    ids = [t["id"] for t in instance["transfers"]]
    for size in range(len(ids) + 1):
        for dropped in combinations(ids, size):
            balance = instance["balances"].copy()
            for t in instance["transfers"]:
                if t["id"] in dropped:
                    continue
                if balance[t["src"]] < t["amount"]:
                    break
                balance[t["src"]] -= t["amount"]
                balance[t["dst"]] += t["amount"]
            else:
                return size


def tiny(seed):
    rng = random.Random(seed)
    entries = []
    for _ in range(9):
        src, dst = rng.sample(range(4), 2)
        entries.append((src, dst, rng.randint(1, 7)))
    instance = log([rng.randint(0, 4) for _ in range(4)], *entries)
    for t in instance["transfers"]:
        t["id"] = 100 - 7 * t["id"]
    return instance


def test_bounds_and_repairs_against_exhaustive_search():
    for seed in range(64):
        instance = tiny(seed)
        best = exhaustive(instance)
        assert 0 <= task.lower_bound(instance) <= best
        if best:
            repairs = [greedy.solve(instance)] + [obvious.solve(instance, m) for m in obvious.MEMBERS]
            for repair in repairs:
                cost, error = task.validate(instance, {"drop": repair})
                assert not error and best <= cost == len(repair)


def test_generate_deterministic():
    checks.generate_is_deterministic(task)
    for seed in (971, 972, 973):
        instance = task.generate(seed)
        assert all(set(t) == {"id", "src", "dst", "amount"} for t in instance["transfers"])
        assert task.lower_bound(instance) > 0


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


def test_flow_seed_and_exact_small_models():
    from tasks_src.replay import reachable
    for seed in range(12):
        instance = tiny(seed)
        best = exhaustive(instance)
        if not best:
            continue
        moves = reachable.moves(instance)
        initial = instance["balances"]
        flow = reachable.relax(initial, moves)
        assert all(0 <= f <= t[2] for f, t in zip(flow, moves))
        warm = reachable.round_flow(initial, moves, flow, .5)
        ids = [instance["transfers"][i]["id"] for i in warm]
        assert task.validate(instance, {"drop": ids}) == (len(warm), "")
        result, optimal = reachable.improve(initial, moves, warm, set(range(len(moves))), seed)
        ids = [instance["transfers"][i]["id"] for i in result]
        assert optimal and task.validate(instance, {"drop": ids}) == (best, "")


def test_partial_model_honors_later_fixed_debits():
    from tasks_src.replay import reachable
    instance = log([6, 0, 0], (0, 1, 6), (0, 2, 5), (2, 1, 3), (1, 0, 3))
    initial = instance["balances"]
    moves = reachable.moves(instance)
    result, optimal = reachable.improve(initial, moves, {0}, {0}, 42)
    assert optimal and result == {0}


def test_partial_model_matches_brute_force():
    from tasks_src.replay import reachable
    for seed in range(12):
        instance = tiny(seed)
        moves = reachable.moves(instance)
        ids = [t["id"] for t in instance["transfers"]]
        start = {ids.index(key) for key in greedy.solve(instance)}
        free = set(random.Random(seed).sample(range(len(ids)), 5))
        answer, optimal = reachable.improve(instance["balances"], moves, start, free, seed)
        assert optimal and (answer ^ start) <= free
        fixed = start - free
        valid = []
        for count in range(len(free) + 1):
            for choices in combinations(free, count):
                drop = [ids[i] for i in fixed.union(choices)]
                if task.validate(instance, {"drop": drop})[0]:
                    valid.append(len(drop))
        assert len(answer) == min(valid)


def test_solver_deadline_and_seed_replay():
    from tasks_src.replay import reachable
    for seed in (1, 1000, 1001, 1002):
        instance = tiny(seed)
        answer = reachable.solve(instance, seed)
        assert answer == reachable.solve(instance, seed)
        assert task.validate(instance, {"drop": answer}) == (exhaustive(instance), "")
        expired = reachable.solve(instance, seed, deadline=0)
        assert task.validate(instance, {"drop": expired})[0] == len(expired)


def test_tiny_reference_uses_the_same_standalone_solver():
    from tasks_src.replay import reference
    instance = tiny(9)
    answer = reference.solve(instance, time_limit=20, seed=1002)
    assert task.validate(instance, answer) == (exhaustive(instance), "")


def test_flow_rounding_does_not_overdraw_on_reinstatement():
    from tasks_src.replay import reachable
    for seed in range(24):
        instance = tiny(seed)
        transfers = reachable.moves(instance)
        for threshold in (0, .25, .5, .75, 1):
            paid = [d // 2 for a, b, d in transfers]
            dropped = reachable.round_flow(instance["balances"], transfers, paid, threshold)
            ids = [instance["transfers"][i]["id"] for i in dropped]
            assert task.validate(instance, {"drop": ids}) == (len(ids), "")


def test_greedy_rounds_half_paid_in_original_order():
    for seed in range(16):
        instance = tiny(seed)
        transfers = greedy.moves(instance)
        initial = instance["balances"]
        paid = greedy.relax(initial, transfers)
        positions = greedy.round_flow(initial, transfers, paid, .5)
        ids = sorted(instance["transfers"][i]["id"] for i in positions)
        assert greedy.solve(instance) == ids
        cost, error = task.validate(instance, {"drop": ids})
        assert not error and cost == len(ids)


def test_grid_scale():
    for seed in (*range(1, 6), *range(101, 111)):
        instance = task.generate(seed)
        balances = instance["balances"]
        transfers = instance["transfers"]
        assert 28 <= len(balances) <= 36
        assert 0 <= min(balances) <= max(balances) <= 300
        assert 1533 <= len(transfers) <= 1767
        assert all(0 <= t["src"] < len(balances) and 0 <= t["dst"] < len(balances)
                   and t["src"] != t["dst"] and t["amount"] > 0 for t in transfers)
        ids = [t["id"] for t in transfers]
        assert 0 < task.lower_bound(instance) <= len(ids)
        assert task.validate(instance, {"drop": ids}) == (len(ids), "")
        assert task.validate(instance, {"drop": []}) == (None, "negative balance")
