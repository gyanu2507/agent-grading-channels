import itertools
import json
from fractions import Fraction as F

import pytest

from extensions import (
    fresh,
    grouping,
    native,
    rank,
    reversals,
    rules,
    savings,
    transitions,
)
from extensions.sources import HERE


def test_saved_reports():
    for module in (native, rank, reversals, rules, savings, transitions, grouping):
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


def test_paired_transitions():
    from .transitions import report

    fixed = rules.report()
    for name, panels in report().items():
        for k, sweep in panels.items():
            total = (40 if name == "pmed" else 500) // int(k)
            field = "sets_possible" if k == "5" else "certified_at_optimum"
            old = total
            for floor, counts in sweep.items():
                both, fixed_only, adaptive_only, neither = (
                    counts[s]
                    for s in ("both", "fixed_only", "adaptive_only", "neither")
                )
                assert both + fixed_only + adaptive_only + neither == total
                assert both + fixed_only == fixed[name]["five"][field]
                assert both + adaptive_only <= old
                old = both + adaptive_only
                if floor in ("0", "1"):
                    rule = "adaptive" if floor == "0" else "floor"
                    assert old == fixed[name][rule][field]
                    field2 = "sets_challenger" if k == "5" else "challenger"
                    assert (
                        fixed[name]["five"][field2]
                        + counts["challenger_added"]
                        - counts["challenger_lost"]
                        == fixed[name][rule][field2]
                    )
                if floor == "5":
                    assert not adaptive_only


def test_random_partitions():
    from .grouping import moments

    # Exhaust all 90 ordered partitions of six items into three pairs.
    for a, b in [
        ({1, 2, 3}, {2, 3, 4, 5}),
        ({1, 2, 3, 4}, {5, 6}),
        ({1}, {1, 2, 3, 4, 5, 6}),
    ]:
        x, y, v = moments(6, len(a), len(b), len(a & b), 2)
        outcomes = []
        for i in itertools.combinations(range(1, 7), 2):
            left = set(range(1, 7)) - set(i)
            for j in itertools.combinations(left, 2):
                parts = [set(i), set(j), left - set(j)]
                outcomes.append(tuple(sum(s <= side for s in parts) for side in (a, b)))
        assert len(outcomes) == 90
        assert sum(p for p, q in outcomes) == 90 * x
        assert sum(q for p, q in outcomes) == 90 * y
        assert sum((q - p - y + x) ** 2 for p, q in outcomes) == 90 * v


def test_reversal_magnitudes():
    pairs = [
        (F(a, 100), F(b, 100)) for a, b in [(9, 3), (4, 8), (9, 7), (5, 5), (6, 2)]
    ]
    result = reversals.sensitivity(pairs)
    assert result["top"] == [2, 1, 0]
    assert result["at_least_points"]["5"] == 1
    rates = []
    for i in range(len(pairs)):
        sub = native.order(pairs[:i] + pairs[i + 1 :])
        rates.append(round(100 * sub["pairs"]["reversed"] / sub["comparable"], 4))
    assert result["leave_one_entry_out_pct"] == [min(rates), max(rates)]
    for k, v in reversals.report().items():
        assert v["at_least_points"]["0"] == native.report()[k]["pairs"]["reversed"]
