from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from random import Random

import pytest

from . import falsify, grouping, independent, native, ranks, repair
from .repair import FLOOR, TARGET, choose, resources, solve
from .reproduce import load


def test_prefix_scope():
    assert native.conflict("Hello, world.", native.COMMA, {}) == [",", 1, 0]
    forbid = {"forbidden_words": ["cat"]}
    assert native.conflict("a cat!", native.BAN, forbid)
    for s in ["a cat", "catch", "a scatter!", "a cat2!"]:
        assert native.conflict(s, native.BAN, forbid) is None
    args = {"frequency": 2, "keyword": "right", "relation": "less than"}
    assert native.conflict("RIGHT bright", native.COUNT, args) == ["right", 2, 1]
    assert not native.conflict("RIGHT", native.COUNT, args)
    assert not native.conflict("RIGHT twice", native.COUNT, {**args, "keyword": "."})


def test_literal_only():
    assert native.literal("assert f(2, [3]) == 4")[1] == 4
    assert native.literal("assert f(g()) == 4") is None
    assert native.literal("assert f(2) != 4") is None
    assert native.mbpp('{"task_id":1,"test_list":["assert f(2)==3","assert f(2)==4"]}')[
        "conflict_ids"
    ] == [1]


def test_native_receipts():
    report = load("native.json")["ifeval"]
    certs = report["certificates"]
    assert set(certs) == {"374", "1627", "3369", "3371", "3718"}
    for r in certs.values():
        assert r["token_min_max"][1] > r["token_min_max"][2]
        assert r["witness_strict"].count(False) == r["suffix_strict"].count(False) == 1
        assert not all(r["archived_strict"])
    assert sum(all(r["archived_loose"]) for r in certs.values()) == 3
    assert sum(r["archived_scoped"] for r in certs.values()) == 2


def test_conditioning():
    for slots in [[0, 1, 3], [2, 4, 3], [5, 5], [0, 0]]:
        positions = [j for j, v in enumerate(slots) for _ in range(v)]
        for k in [1, 3, 4, 5]:
            for n in range(sum(slots) + 1):
                counts = Counter(
                    sum(s.count(i) >= k for i in range(len(slots)))
                    for s in combinations(positions, n)
                )
                assert grouping.conditional(slots, n, k) == {
                    i: F(t, counts.total()) for i, t in counts.items()
                }


def test_bitpacked_groups():
    for k in (4, 5):
        columns = [
            sum(x << 2 * i for i, x in enumerate(column))
            for column in zip(*product([0, 1], repeat=5), strict=True)
        ]
        code = ranks.score(columns, list(range(5)), k)
        assert [(code >> (2 * i)) & 3 for i in range(32)] == [
            i.bit_count() >= k for i in range(32)
        ]
    assert ranks.compare([5, 5, 4, 3], [1, 2, 3, 1]) == (2, 1, [2], 1)
    assert ranks.compare([5, 5, 4], [3, 2, 3]) == (1, 1, [0, 2], 0)


def test_common_program_and_budget():
    a, b = (0, 2, TARGET), (1, 2, TARGET)
    assert not choose([solve([[a], [b]], [i]) for i in [0, 1]], 2, 4)
    assert choose([solve([[a], [b]], [0, 1])], 2, 4)
    assert not choose([solve([[a], [a]], [0])], 2, 3)
    assert not choose([solve([[a], [a]], [0], cap=1)], 2, 4)
    assert choose([solve([[a], [a]], [0])], 2, 4)[:3] == (0, 0, 4)
    with pytest.raises(ValueError):
        solve([[a]], [0], floor=0)


def test_peak_is_not_additive():
    action = (0, (1, 2), 3, TARGET)
    menus = [[action], [action]]
    assert resources(menus, (2, 4), 3, 2)[:3] == (0, 0, (2, 4))
    assert resources(menus, (2, 3), 3, 2) is None
    assert resources(menus, (2, 4), 2, 2) is None
    with pytest.raises(ValueError):
        resources(menus, (2,), 3, 2)


def test_exhaust_resource_plans():
    rng = Random(1941)
    for _ in range(120):
        menus = [
            [
                (
                    a,
                    (rng.randint(1, 5), rng.randint(0, 3)),
                    rng.randint(1, 3),
                    F(rng.randint(0, 7), 100),
                )
                for a in [0, 0, 1, 1]
            ]
            for i in range(3)
        ]
        valid = []
        for s in combinations(range(3), 2):
            for opts in product(*(menus[i] for i in s)):
                if len({x[0] for x in opts}) > 1 or any(
                    x[2] > 2 or x[3] < FLOOR for x in opts
                ):
                    continue
                costs = tuple(sum(x[1][j] for x in opts) for j in (0, 1))
                if costs[0] > 6 or costs[1] > 4:
                    continue
                valid.append(
                    (
                        sum(max(TARGET - x[3], 0) for x in opts),
                        sum(x[3] < TARGET for x in opts),
                        costs,
                        opts[0][0],
                    )
                )
        result = resources(menus, (6, 4), 2, 2)
        assert (result[:4] if result else None) == min(valid, default=None)


def test_reject_unproved_decision():
    assert independent.decision(100, 95, 1)
    assert not independent.decision(100, 100, 96)
    with pytest.raises(ValueError):
        independent.decision(100, 96, 95)
    # An improvement relative to greedy can overstate the actual gain M/W - M/G.
    assert 1 - F(95, 100) == TARGET > F(80, 95) - F(80, 100)


def test_frontier_and_mutation():
    rows = grouping.data()
    expected = load("repair.json")
    assert repair.main(rows) == expected
    assert falsify.controls() == load("controls.json")
    bad = next(x for x in rows if x["changes"][0])
    bad["changes"][0][0][0] = 0
    with pytest.raises(AssertionError):
        repair.menu(bad)
