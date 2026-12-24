import json
from fractions import Fraction
from itertools import combinations_with_replacement, pairwise
from math import comb
from pathlib import Path

import pytest

from decision.power import rejection_prob
from offline import gains, guarantees, margins, power
from thresholds.validate import datasets


def saved(name):
    return json.loads(Path(__file__).with_name(name + ".json").read_text())


def test_uniform_guarantee():
    for g in range(1, 26):
        for w in range(1, g + 1):
            required = guarantees.repair(g, w, "3/5")
            if w == g:
                assert required is None
                continue
            assert required == min(Fraction(3, 5), 1 - Fraction(w, g))
            for m in range(1, w + 1):
                for r in range(m, g + 1):
                    assert Fraction(r, m) >= Fraction(r, g) + required
                    assert Fraction(r, g) < Fraction(r, g) + required


def test_panel_maximum_and_failure_to_transfer():
    for witnesses in combinations_with_replacement(range(6, 11), 5):
        rows = [{"greedy": 10, "candidate": w} for w in witnesses]
        for k in range(1, 6):
            bound = guarantees.panel_margin(rows, k, "1/2")
            for step in range(1, 6):
                assert (sum(w <= 10 - step for w in witnesses) >= k) == (
                    bound is not None and bound >= Fraction(step, 10)
                )
    initial = datasets()[1]["initial"]
    assert (
        sum(
            guarantees.panel_margin(s, 4) >= Fraction(4, 171)
            for s in zip(*[iter(initial)] * 5, strict=True)
        )
        == 98
    )


def test_noise_bound():
    for g in range(1, 25):
        for w in range(1, g + 1):
            for e in (Fraction(0), Fraction(1, 99), Fraction(1, 3), Fraction(1, 2)):
                t, s = guarantees.certificate(g, w, e)
                assert t == w * (1 + e)
                assert (g - s) * (1 - e) <= t < (g - s + 1) * (1 - e)
                assert (s > 0) == (e < Fraction(g - w, g + w))
    assert guarantees.certificate(101, 99, "1/100")[1] == 0
    with pytest.raises(ValueError):
        guarantees.certificate(100, 99, 1)
    with pytest.raises(ValueError):
        guarantees.panel_margin([], 1)


def test_matching_and_grouping():
    results = margins.report(verify=True)
    assert results == saved("margins")
    policy = guarantees.report()
    assert policy == saved("guarantees")
    for name, table in results.items():
        for k, rule in (("4", "four"), ("5", "five")):
            assert table["5"][rule][0] == policy[name][k]["original"]
            assert table["0"][rule][0] == 100 - policy[name][k]["abstain"]
            counts = [table[str(p)][rule] for p in margins.MARGINS]
            assert all(sum(x) == 100 for x in counts)
            assert all(a[0] >= b[0] and a[1] <= b[1] for a, b in pairwise(counts))
    assert results["fit"]["5"]["five"] == [68, 32, 0]
    assert results["codec"]["5"]["five"] == [97, 0, 3]


def test_grade_ceiling():
    data = gains.report()
    assert data == saved("gains")
    for subset in data.values():
        for group in subset.values():
            for key in ("starter", "best_per_input"):
                values = group[key]
                for point, n in values["attempts"].items():
                    assert n <= values["room_up_to_one"][point] <= group["attempts"]
                    assert (
                        values["all_six"][point]
                        <= values["case_means"][point]
                        <= group["cases"]
                    )
    assert data["all"]["both"]["best_per_input"]["attempts"]["1"] == 176
    assert data["strict"]["both"]["starter"]["room_up_to_one"]["5"] == 0


@pytest.mark.parametrize("denom", [20, 60])
def test_binomial_boundaries(denom):
    theta = 0.72
    values = power.conditional(160, 1 / denom, theta)
    for d, val in enumerate(values):
        tail = 0
        expected = 0
        for k in range(d // 2 + 1):
            tail += comb(d, k)
            if 2 * tail * denom > 2**d:
                break
            expected += comb(d, k) * (
                theta**k * (1 - theta) ** (d - k) + (1 - theta) ** k * theta ** (d - k)
            )
        assert val == pytest.approx(expected, abs=1e-12)


def test_registered_power():
    for a, b in [(0.25, 0.25), (0.2, 0.3), (0.09, 0.04), (0.02, 0.01)]:
        expected, _ = rejection_prob(a, b, 96)
        cond = power.conditional(96, 0.05, a / (a + b))
        assert power.mixture(96, a + b, cond) == pytest.approx(expected, abs=1e-12)
    with pytest.raises(ValueError):
        power.plan(0.05, 0.1, 0.05, 96)


def test_all_plans():
    data = power.report()
    assert data == saved("power")
    assert data["live"]["single"]["5"]["80"]["pairs"] == 384
    assert data["fixed_mix"]["single"]["5"]["90"]["pairs"] == 512
