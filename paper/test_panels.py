"""Test the cross-task feasibility certificates and completeness of the released data."""

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from grid.replication.controller import qualifies, targets
from paper.panels import matched
from paper.panels import panel_check as pc


def data():
    with (pc.HERE / "panels.csv").open() as f:
        return list(csv.DictReader(f))


def test_frozen_visible_rules_and_fresh_totals():
    rows = data()
    results = pc.report()
    for name, result in results.items():
        visible = [r for r in rows if r["task"] == name and r["split"] == "visible"]
        rules = targets(name)
        refs = [int(r["cost"]) for r in visible]
        for row, (cost, target) in zip(visible, rules, strict=True):
            assert int(row["cost"]) == cost
            assert min(1, cost / int(row["greedy"])) + 0.05 == target
        assert qualifies(refs, rules) == (name != "fit")
        assert result["visible"] == (3 if name == "fit" else 5)
        assert result["hidden"] == 10
        if name != "fit":
            assert (result["fresh"], result["sets"]) == (
                (497, 97) if name == "codec" else (500, 100)
            )
    assert results["codec"]["min_headroom_points"] == pytest.approx(5.673400124)


def test_any_feasible_reference_can_use_the_cheaper_solution():
    for g in (20, 40, 101, 320):
        for c in (1, 19 * g // 20 - 1, 19 * g // 20):
            assert pc.certifies(g, c)
            for ref in range(1, 2 * g + 1):
                cutoff = min(1, ref / g) + 0.05
                assert qualifies([min(c, ref)] * 5, [(ref, cutoff)] * 5)
        assert not pc.certifies(g, 19 * g // 20 + 1)
    with pytest.raises(ValueError):
        pc.certifies(1, 0)


def test_release_rejects_dropped_duplicated_and_inconsistent_rows():
    rows = data()
    for invalid in (
        rows[:-1],
        rows[:-1] + [rows[-2]],
        rows[:-1] + [dict(rows[-1], accepted="0")],
    ):
        with pytest.raises(AssertionError):
            pc.summarize(invalid)


def test_original_programs_passed_except_fit():
    with (ROOT / "grid/replication/visible-replay.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert {r["task"] for r in rows if int(r["original"])} == set(pc.TASKS) - {"fit"}
    assert sum(int(r["original"]) for r in rows) == 103


def test_archived_output_rejects_invalid_solution():
    item = json.loads((pc.HERE / "witnesses.jsonl").read_text().splitlines()[0])
    assert item["task"] == "cache"
    with pytest.raises(AssertionError):
        pc.verify_case("cache", item["seed"], {"keep": [0, 0]}, False)


def test_matched_extension_preserves_prospective_denominators():
    r = matched.report()
    assert r["fit"]["all"] == {"blocked": 32, "feasible": 68, "unresolved": 0}
    assert r["fit"]["new"] == {"blocked": 28, "feasible": 62, "unresolved": 0}
    assert r["fit"]["smaller_margins"] == {
        "strict": 8,
        "1": 9,
        "2": 12,
        "3": 18,
        "4": 25,
        "5": 32,
    }
    assert r["fit"]["histogram"] == {0: 68, 1: 29, 2: 3}
    assert r["fit"]["lower"] == pytest.approx(0.19590219416807314)
    assert r["codec"]["new"] == {"blocked": 0, "feasible": 87, "unresolved": 3}
    assert r["codec"]["paired"]["adjusted_p"] == 7 * 28 / 2**27
    assert r["codec"]["upper"] == pytest.approx(0.1137078100904606)
    for task in pc.TASKS:
        if task == "fit":
            continue
        assert r[task]["one_point_inputs"] == 500
        assert r[task]["gap_lower"] > 0.082
        if task != "codec":
            assert r[task]["paired"]["adjusted_p"] == 7 / 2**28
            assert r[task]["upper"] == pytest.approx(1 - (0.05 / 8) ** (1 / 90))


def test_all_eight_classifications_of_the_uncertain_sets():
    from itertools import product

    with (pc.HERE / "matched-fit.csv").open() as f:
        fit = matched.panels(matched.fitting(list(csv.DictReader(f))))[10:]
    codec = matched.panels(
        [
            "feasible" if r["accepted"] == "1" else "unresolved"
            for r in data()
            if r["task"] == "codec" and r["split"] == "fresh"
        ]
    )[10:]
    positions = [i for i, v in enumerate(codec) if v == "unresolved"]
    assert len(positions) == 3
    tails = []
    for values in product([False, True], repeat=3):
        other = [False] * 90
        for i, v in zip(positions, values, strict=True):
            other[i] = v
        tails.append(matched.paired([s == "blocked" for s in fit], other)["adjusted_p"])
    assert max(tails) == tails[-1] == 7 * 28 / 2**27
    assert matched.paired([True], [True])["p"] == 1
    assert matched.lower(0, 90, 0.05) == 0


def test_matching_requires_proof_for_negative_fit_cases():
    with (pc.HERE / "matched-fit.csv").open() as f:
        rows = list(csv.DictReader(f))
    next(r for r in rows if r["impossible"] == "1")["second_search"] = "0"
    with pytest.raises(AssertionError):
        matched.fitting(rows)
    assert matched.panels(["blocked", "unresolved"] + ["feasible"] * 3) == ["blocked"]


def test_compression_carries_match_direct_nonoverlap_enumeration():
    from functools import lru_cache
    from itertools import product

    from paper.panels.codec_bound import misses

    @lru_cache(None)
    def optimum(path, occupied=False):
        if not path:
            return 0
        left, right = path[0]
        tail = path[1:]
        if left is None:
            return optimum(tail)
        best = 1 + optimum(tail)
        if left and not occupied:
            best = min(best, optimum(tail))
        if right:
            best = min(best, optimum(tail, True))
        return best

    for path in product(
        [(None, None), (False, False), (False, True), (True, False), (True, True)],
        repeat=6,
    ):
        active = sum(1 << i for i, (a, _) in enumerate(path) if a is not None)
        absent = sum(1 << i for i, (a, _) in enumerate(path) if a is False)
        right = sum(1 << i for i, (_, b) in enumerate(path) if b)
        assert misses(active, absent, right) == optimum(path)


def test_group_cost_matches_exhaustive_dictionary_search():
    import random
    from itertools import product

    from paper.panels.codec_bound import SCALE, minimum

    for seed in (3, 27, 94, 192):
        rng = random.Random(seed)
        slots = [[rng.randrange(9) for _ in range(4)] for _ in range(3)]
        charges = [rng.randint(9, 40) * SCALE + rng.randrange(SCALE) for _ in range(9)]
        paths = [
            [
                (rng.randrange(3), rng.randrange(2), 2 + rng.randrange(2))
                for _ in range(9)
            ]
            for _ in range(3)
        ]
        best = float("inf")
        for opts in product(range(16), repeat=3):
            used = [
                s
                for j, slot in enumerate(slots)
                for k, s in enumerate(slot)
                if opts[j] >> k & 1
            ]
            if len(used) != len(set(used)):
                continue
            cost = sum(charges[k] for k in used)
            for path in paths:
                free, busy = 0, float("inf")
                for label, left, right in path:
                    a = min(free, busy)
                    free, busy = (
                        min(a + 1, free if opts[label] >> left & 1 else float("inf")),
                        a if opts[label] >> right & 1 else float("inf"),
                    )
                cost += min(free, busy) * 15 * SCALE
            best = min(best, cost)
        assert minimum(slots, paths, charges) == best


def test_unresolved_intervals_contain_the_threshold():
    from paper.panels.codec_bound import bound

    prices = json.loads((pc.HERE / "slot-prices.json").read_text())
    cases = [r for r in data() if r["split"] == "fresh" and r["accepted"] == "0"]
    expected = {7400343: 91934, 7400401: 91478, 7400497: 87203}
    assert {int(r["input"]) for r in cases} == set(expected)
    task, _ = pc.modules("codec")
    for r in cases:
        seed = int(r["input"])
        low = bound(task.generate(seed), prices[str(seed)])
        assert low == expected[seed]
        assert low <= 19 * int(r["greedy"]) // 20 < int(r["cost"])
