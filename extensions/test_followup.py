import itertools
import json
from fractions import Fraction as F

import pytest

from extensions import fresh, native, rank, rules, savings
from extensions.sources import HERE


def test_saved_reports():
    for module in (native, rank, rules, savings):
        name = module.__name__.split(".")[-1]
        assert module.report() == json.loads((HERE / f"{name}.json").read_bytes())


def test_swap_against_direct_search():
    np = pytest.importorskip("numpy")
    for seed in range(10):
        rng = np.random.default_rng(seed)
        coords = rng.integers(0, 100, (12, 2))
        d = np.abs(coords[:, None, :] - coords[None, :, :]).sum(axis=2)
        selection = []

        def cost(s, d=d):
            return int(d[s].min(axis=0).sum())

        universe = set(range(len(d)))
        for _ in range(4):
            selection.append(
                min((cost(selection + [j]), j) for j in universe - set(selection))[1]
            )
        current = cost(selection)
        costs = [current]
        for _ in range(5):
            c, i, j = min(
                (cost([v for v in selection if v != i] + [j]), i, j)
                for i in selection
                for j in universe - set(selection)
            )
            if c < current:
                selection.remove(i)
                selection.append(j)
                current = c
            costs.append(current)
        assert fresh.medians(d, 4) == (costs[0], costs[1], costs[-1])


def test_adaptive_guarantees():
    for m, w, g in itertools.combinations_with_replacement(range(1, 30), 3):
        values = rules.compare(g, w, m, m)
        for name in ("adaptive", "floor"):
            v = values[name]
            if v is not None:
                assert F(m, g) < v <= 1
                if name == "floor":
                    assert v - F(m, g) >= F(1, 100)
        assert (values["adaptive"] is None) == (w == g)
        assert (values["cap"] == F(m, g)) == (g == m)
    assert rules.compare(100, 99, 97, 97)["adaptive"] > F(97, 99)


def test_all_denominators():
    out = rules.report()
    for family, total in (("pmed", 40), ("assignment", 500), ("cover", 500)):
        for rule, v in out[family].items():
            assert v["certified_at_optimum"] + v["blocked"] + v["abstain"] == total
            assert v["challenger"] <= v["certified_at_optimum"]
            if rule in ("adaptive", "floor"):
                assert v["baseline"] == v["blocked"] == 0
                assert v["sets_possible"] + v["sets_abstained"] == total // 5
    assert out["pmed"]["five"]["blocked"] == 40
    assert out["assignment"]["adaptive"]["abstain_despite_room"] == 27


def test_ties_and_reversals():
    assert native.order([(1, 2), (2, 1), (2, 1)])["pairs"] == {
        "both_tied": 1,
        "reversed": 2,
    }
    assert rank.scores([0, 1]) == [0.5] * 6
    assert rank.scores([0.80, 0.90, 0.95, 0.99, 1.0])[1:] == [1, 0.8, 0.6, 0.4, 0.2]
    a = rank.report()
    assert a["grid"]["cells"] == 64 and a["grid"]["n_per_system"] == 320
    assert a["menu"]["n_per_system"] == 288 and a["excluded"]["n_per_system"] == 261
    assert all(x == [0, 0, 0] for x in a["grid"]["overall_changes"])


def test_resource_denominators():
    a = savings.report()
    assert a["both"]["seconds"] == pytest.approx(
        a["composer"]["seconds"] + a["sol"]["seconds"]
    )
    assert a["both"]["graded"] == 23 and a["both"]["slots"] == 24
    assert a["both"]["known"] == 21
