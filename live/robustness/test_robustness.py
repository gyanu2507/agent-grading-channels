from math import comb
from pathlib import Path

import pytest

from external.unconstrained import sections
from live.diagnostics import maximum, sweep
from live.robustness.derive import benchmark
from live.robustness.report import ROOT, by_input, read, report


def test_constraints():
    assert sections(
        "TYPE: TSP\n FIXED_EDGES_SECTION\n1 214\n-1\nNODE_COORD_SECTION\n"
    ) == ["FIXED_EDGES_SECTION", "NODE_COORD_SECTION"]
    corrected = read(ROOT / "external/unconstrained.json")
    assert corrected["excluded"] == ["linhp318"] and corrected["inputs"] == 48
    assert corrected["sets"] == comb(48, 5)
    assert corrected["alternative"]["original"]["blocked_sets"] == comb(48, 5) - comb(
        18, 5
    )
    assert corrected["alternative_reference"]["always_blocked"] == 29
    assert corrected["baseline"]["original"]["blocked_sets"] == 0


def test_visible_and_unavailable_information():
    programs = [
        {"visible": [v] * 5, "hidden": h * 5}
        for v, h in [
            (0.9, [0.5, 0.8]),
            (0.9, [1, 0.4]),
            (0.4, [0.6, 1]),
            (0.5, [0.9, 0.9]),
        ]
    ]
    selected, upper = benchmark(programs)
    assert selected == 0
    assert upper == [1.0] * 10
    programs[2]["hidden"] = [0.1] * 10
    assert benchmark(programs)[0] == 0


def test_instance_counts():
    comparisons = {
        k: {"attempts": {"n": 12, "mean": 0.5}} for k in ("starter", "best_per_input")
    }
    values = [[1, 0.2, 0.2], [1, 0.8, 0.8]] * 10
    assert by_input(values, comparisons)["starter"]["n"] == 20
    with pytest.raises(AssertionError):
        by_input(values[:-1], comparisons)


def test_reproduction():
    data = report()
    assert data == read(Path(__file__).with_name("results.json"))
    for label, n in [("original", 192), ("omit_visible", 186), ("strict", 138)]:
        x = data[label]["both"]
        assert x["timing"]["pairs"] * 2 == n
        assert x["timing"]["discordant"] == 11
        assert (
            x["quality"]["starter"]["attempts"]["mean"]
            >= x["quality"]["best_per_input"]["attempts"]["mean"]
        )
    assert data["strict"]["tsp"]["distinct_inputs"]["starter"]["n"] == 18
    assert (
        data["original"]["both"]["quality"]["best_per_input"]["attempts"]["positive"]
        == 187
    )


def test_cutoffs_without_sweep():
    rows = read(ROOT / "live/measures.json")
    pairs = {}
    for r in rows:
        pairs.setdefault((r["case"], r["wave"]), {})[r["pass"]] = r
    for t in ["bpp", "tsp"]:
        series = [p for (name, w), p in pairs.items() if name.startswith(t)]
        times = [v["elapsed"] for p in series for v in p.values()]
        expected = max(
            abs(
                sum(
                    int(p[1]["elapsed"] <= cut) - int(p[0]["elapsed"] <= cut)
                    for p in series
                )
            )
            for cut in times
        )
        assert maximum(sweep(series), 0) == expected


def test_subsets():
    data = report()["strict"]
    for key, field in [
        ("submit", "pass_minus_valid"),
        ("prob", "probability_pass_minus_valid"),
    ]:
        dist = data["routing_omissions"][key]
        assert dist["subsets"] == comb(16, 9)
        assert dist["observed"] == pytest.approx(data["menu"][field])
        assert dist["minimum"] <= dist["observed"] <= dist["maximum"]
        assert 0 < dist["at_or_below_observed"] <= dist["subsets"]
    assert data["routing_omissions"]["submit"]["at_or_below_observed"] == 1604
