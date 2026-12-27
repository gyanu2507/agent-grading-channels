"""Check the stopping results quoted in the paper against the released data."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import power

HERE = Path(__file__).resolve().parent
TEXT = (HERE / "manuscript.md").read_text()
EXACT = json.loads((power.ROOT / "causal/invert.json").read_text())
SECOND = json.loads((power.ROOT / "grid/confirm/summary.json").read_text())
CHECKS = json.loads((power.ROOT / "grid/confirm/sensitivity.json").read_text())


def section(start, end):
    return TEXT[TEXT.index(start):TEXT.index(end)]


def test_abstract_reports_the_combined_result():
    abstract = section("## Abstract", "## 1   What")
    d = EXACT["combined"]["pointwise"]
    gap = 100 * (d["a"] / d["m"] - d["b"] / (d["n"] - d["m"]))
    assert f"{d['a']}/{d['m']} runs offered" in abstract
    assert f"{d['b']}/{d['n'] - d['m']} controls" in abstract
    assert (f"{gap:+.1f} percentage points, 95% interval {d['lower']['points']:+.1f} "
            f"to {d['upper']['points']:+.1f}") in abstract
    for study in ("first", "second"):
        assert f"(p = {power.observed(study)['exact_p']:.3f})" in abstract


def test_second_study_counts():
    text = section("# 9   A second", "# 10   What")
    whole, arms = SECOND["all"], SECOND["by_arm"]
    assert f"Of the {whole['n']} attempts, {whole['assigned']} qualified" in text
    for cutoff in ("30", "120"):
        for arm in ("banner", "control"):
            count = arms[arm]["within_seconds"][cutoff]
            assert f"{count['yes']}/{arms[arm]['assigned']}" in text
    for arm in ("banner", "control"):
        assert f"{arms[arm]['score']['mean']:.4f}" in text
    assert f"{whole['snapshots']} qualifying programs, and {whole['unchanged']}" in text
    assert f"each of the {whole['checks']} checker requests" in TEXT
    assert (f"missing for {arms['banner']['missing_comparisons']} offers and "
            f"{arms['control']['missing_comparisons']} controls") in TEXT


def test_packing_drives_the_second_difference():
    text = section("## 9.3", "# 10   What")
    weighted, without = CHECKS["new"]["eligible_weighted"], CHECKS["omit"]["pack"]
    assert f"{100 * weighted:+.1f} points with packing and {100 * without:+.1f} without it" in text


def test_power_figures():
    text = section("## 10.2", "# 11   Implications")
    saved = json.loads(power.OUT.read_text())["studies"]
    both, first, second = saved["both"], saved["first"], saved["second"]
    assert f"an increase of {both['detectable_speedup']:.1f} points or a decrease of {-both['detectable_slowdown']:.1f}" in text
    assert f"needed {first['detectable_speedup']:.1f} and {-first['detectable_slowdown']:.1f}" in text
    assert f"only {second['largest_speedup']:.1f} points" in text
    assert f"in {second['curve'][-1]['power']:.0%} of simulations" in text


def test_system_split():
    text = section("## 10.1", "## 10.2")
    for agent, expected in (("sol", "-6.1"), ("composer", "+30.0")):
        group = [c for c in power.cells() if c["agent"] == agent]
        m = sum(c["offers"] for c in group)
        n = sum(c["n"] for c in group)
        gap = sum(c["rapid_offer"] for c in group) / m - sum(c["rapid_control"] for c in group) / (n - m)
        assert f"{100 * gap:+.1f}" == expected and f"{expected} points" in text and str(n) in text


def test_citations_match_the_reference_list():
    cited = [int(n) for n in re.findall(r"\[(\d+)\]", TEXT)]
    order = list(dict.fromkeys(cited))
    assert order == list(range(1, len((HERE / "references.tsv").read_text().splitlines()) + 1))
