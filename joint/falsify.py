"""Construct small failures of tempting shortcuts and check by enumeration."""

from fractions import Fraction as F
from itertools import combinations, product
from random import Random

from .repair import FLOOR, TARGET, choose, solve


def brute(menus, k, budget, cap, mixed):
    candidates = []
    for ids in combinations(range(len(menus)), k):
        for actions in product(*(menus[i] for i in ids)):
            if not mixed and len({a for a, t, x in actions}) != 1:
                continue
            if (
                min(x for a, t, x in actions) < FLOOR
                or max(t for a, t, x in actions) > cap
            ):
                continue
            moves = sum(t for _, t, x in actions)
            if moves > budget:
                continue
            loss = sum(max(F(0), TARGET - x) for a, t, x in actions)
            candidates.append((loss, sum(x < TARGET for a, t, x in actions), moves))
    return min(candidates, default=None)


def controls():
    rng = Random(401932)
    trials = 0
    attainable = 0
    mismatch = {"program": 0, "budget": 0, "ceiling": 0}
    for _ in range(250):
        menus = [
            [
                (a, rng.randint(1, 9), F(rng.choice((0, 1, 2, 4, 5, 6)), 100))
                for a in [0, 1]
            ]
            for i in range(5)
        ]
        cap = rng.choice((5, 9))
        budget = rng.choice((12, 22, 36))
        for k in [4, 5]:
            for mixed in [True, False]:
                tables = [
                    solve(menus, arms, cap=cap, budget=budget)
                    for arms in ([(0, 1)] if mixed else [(0,), (1,)])
                ]
                result = choose(tables, k, budget)
                truth = brute(menus, k, budget, cap, mixed)
                assert (None if result is None else result[:3]) == truth
                trials += 1
                attainable += truth is not None
                if mixed:
                    continue
                if not truth:
                    mismatch["program"] += (
                        brute(menus, k, budget, cap, True) is not None
                    )
                    mismatch["budget"] += brute(menus, k, 100, cap, False) is not None
                    mismatch["ceiling"] += (
                        brute(menus, k, budget, 100, False) is not None
                    )
    return {
        "checks": trials,
        "attainable": attainable,
        "false_positives_if_constraint_removed": mismatch,
    }
