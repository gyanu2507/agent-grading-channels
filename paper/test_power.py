import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import power

SAVED = json.loads(power.OUT.read_text()) if power.OUT.exists() else {}


def test_cells_match_the_released_studies():
    cells = power.cells()
    totals = {s: [sum(c[k] for c in power.select(cells, s)) for k in ("n", "offers", "rapid_offer", "rapid_control")]
              for s in power.STUDIES}
    assert totals == {"first": [103, 49, 39, 38], "second": [175, 83, 75, 88], "both": [278, 132, 114, 126]}
    assert {c["agent"] for c in power.select(cells, "second")} == {"sol"}


def test_observed_tests_match_the_registered_values():
    root = power.ROOT / "grid"
    first = json.loads((root / "replication/results.json").read_text())["pooled"]["exact_p"]
    assert power.observed("first")["exact_p"] == pytest.approx(first)
    assert power.observed("second")["exact_p"] == pytest.approx(0.5336673539055763)
    assert power.observed("both")["expected"] == pytest.approx(
        power.observed("first")["expected"] + power.observed("second")["expected"])


def test_speedups_cannot_exceed_the_slow_share():
    rates = power.control_rates()
    assert rates == {"sol": 122 / 126, "composer": 4 / 20}
    for study in power.STUDIES:
        group = power.select(power.cells(), study)
        n = sum(c["n"] for c in group)
        slow = sum(c["n"] * (1 - rates[c["agent"]]) for c in group) / n
        assert power.effect(group, rates, 1) == pytest.approx(slow)
        assert power.effect(group, rates, -1) == pytest.approx(slow - 1)
        assert power.effect(group, rates, 0) == 0


def test_shift_moves_only_the_eligible_runs():
    assert power.shifted(.2, .5) == pytest.approx(.6)
    assert power.shifted(.2, -.5) == pytest.approx(.1)
    assert power.shifted(.2, 0) == .2


def test_test_keeps_its_level_without_an_effect():
    for study in power.STUDIES:
        assert power.rejection(study, 0, repetitions=1500, seed=3) <= .065


def test_saved_curves_agree_with_a_fresh_simulation():
    assert set(SAVED["studies"]) == set(power.STUDIES)
    for study in power.STUDIES:
        curve = SAVED["studies"][study]["curve"]
        assert [p["effect"] for p in curve] == sorted(p["effect"] for p in curve)
        for point in (curve[0], curve[len(curve) // 3], curve[-1]):
            fresh = power.rejection(study, point["share"], repetitions=800, seed=91)
            assert fresh == pytest.approx(point["power"], abs=.07)


def test_detectable_effects_interpolate_between_points():
    curve = [dict(effect=e, power=p) for e, p in ((-20, .9), (-10, .7), (0, .05), (4, .3))]
    assert power.detectable(curve, -1) == pytest.approx(-15)
    assert power.detectable(curve, 1) is None
