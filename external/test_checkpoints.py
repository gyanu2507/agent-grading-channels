"""Verify fixed decision panels and executable edits on small synthetic instances."""

import itertools
import random
from fractions import Fraction

import pytest

from . import checkpoints as cp
from . import regenerate as source
from . import sensitivity


def test_global_splits_and_unique_groups():
    for task, n, k in (("tsp", 49, 4), ("bpp", 80, 2)):
        visible, hidden = cp.split(task, n)
        assert not set(visible) & set(hidden)
        pools = {j: visible for j in range(k)}
        rows = list(cp.choose(task, pools, hidden))
        assert rows == list(cp.choose(task, pools, hidden))
        assert (
            len(rows)
            == len({frozenset(r[2]) for r in rows})
            == len({frozenset(r[3]) for r in rows})
            == 16
        )
        for index, v, a, b in rows:
            assert index % k == v
            assert len(set(a)) == 5 and set(a) <= set(visible)
            assert len(set(b)) == 10 and set(b) <= set(hidden)


def test_all_solver_ids_are_distinct():
    ids = []
    for task, k in (("tsp", 4), ("bpp", 2)):
        ids.extend(cp.program_id(task, 0, j) for j in range(k))
        ids.extend(cp.program_id(task, i, 0) for i in (1, 2, 3))
    assert len(ids) == len(set(ids))


def test_tour_programs():
    rng = random.Random(419)
    for size in (16, 19, 25):
        points = [(rng.randrange(50), rng.randrange(50)) for _ in range(size)]
        d = source.matrix(points)
        assert cp.nearest_from(d, 0) == source.nearest(d)
        for program in range(4):
            for start in range(4):
                route = cp.routing(d, program, start)
                assert route == cp.routing(d, program, start)
                assert source.tour_cost(route, points, d) > 0


def test_pair_search():
    rng = random.Random(246)
    for n in range(2, 16):
        w = sorted(rng.choices(range(1, 13), k=n))
        options = list(itertools.combinations(range(n), 2))
        for c in range(1, 25):
            possible = [(i, j) for i, j in options if w[i] + w[j] <= c]
            for narrow in (False, True):
                pair = cp.fullest_pair(list(range(n)), w, c, narrow)
                if not possible:
                    assert pair is None
                    continue

                def key(pair, w=w, narrow=narrow):
                    i, j = pair
                    return w[i] + w[j], (w[j] - w[i]) * (-1 if narrow else 1)

                assert key(pair) == max(map(key, possible))


def test_packing_programs():
    rng = random.Random(715)
    for n in range(3, 37, 3):
        w = [rng.randint(250, 500) for _ in range(n)]
        for j in range(4):
            for value in (0, 1):
                bins = cp.packing(w, 1000, j, value)
                assert bins == cp.packing(w, 1000, j, value)
                assert source.pack_cost(bins, w, 1000) >= sum(w) / 1000


def test_start_must_qualify():
    plan = [(0, 0, tuple(range(5)), tuple(range(5, 15)))]
    with pytest.raises(AssertionError):
        cp.build("bpp", ([1] * 15, lambda *_: 2, plan))


def test_threshold_endpoints():
    for g in range(1, 120):
        for m in range(1, g + 1):
            by_m = Fraction(m, m) >= Fraction(m, g) + Fraction(1, 20)
            by_g = Fraction(g, m) >= Fraction(g, g) + Fraction(1, 20)
            assert (sensitivity.status(m, g) == "always_blocked") == (not by_g)
            assert (sensitivity.status(m, g) == "always_feasible") == by_m
            assert (sensitivity.status(m, g) == "depends") == (by_g and not by_m)
    assert len(list(sensitivity.table(cp.HERE / "sensitivity.csv"))) == 8
