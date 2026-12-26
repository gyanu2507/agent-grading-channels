from collections import Counter
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, product
from math import comb

from . import analysis, archive, bounds, curve, extract
from .reproduce import load


def test_words():
    assert extract.indicators("ALL\nPass. Invalid.") == {
        "word": 1,
        "other": 0,
        "valid": 1,
        "literal": 1,
    }
    assert extract.indicators("NOT all pass but 2 passed")["other"]
    assert not extract.indicators("passive passable bypass _passes")["word"]
    assert extract.indicators("All passed")["literal"] == 0
    assert extract.indicators("not passing")["word"]
    assert not extract.indicators(
        archive.outside("Checked. ```bash\nall pass\n``` ok ```pass")
    )["word"]


def test_every_signed_multiset():
    for n in range(1, 9):
        for v in combinations_with_replacement([-1, 0, 1], n):
            for m in range(n + 1):
                assert analysis.ways(list(v), m) == Counter(
                    sum(x) for x in combinations(v, m)
                )


def test_blocked_tail():
    groups = [[-1, 0, 1], [1, 1, 1, 0], [-1, -1]]
    draws = list(
        product(
            *(
                list(combinations(range(len(g)), k))
                for g, k in zip(groups, [2, 1, 2], strict=True)
            )
        )
    )
    scores = [
        sum(g[i] for g, idx in zip(groups, draw, strict=True) for i in idx)
        for draw in draws
    ]
    baseline = Fraction(sum(scores), len(scores))
    for draw, s in zip(draws, scores, strict=True):
        rows = [
            (j, int(i in idx), {"z": x}, 0)
            for j, (g, idx) in enumerate(zip(groups, draw, strict=True))
            for i, x in enumerate(g)
        ]
        a = analysis.exact(rows, "z")
        assert a["tail"] == [
            sum(abs(v - baseline) >= abs(s - baseline) for v in scores),
            len(draws),
        ]
        assert a["overlap"] == 7


def test_holm():
    p = analysis.holm({k: {"tail": [n, 100]} for k, n in enumerate([4, 1, 5, 99])})
    assert p == {1: 0.04, 0: 0.12, 2: 0.12, 3: 0.99}


def test_population_coverage():
    # Enumerate joint potential-outcome types, including unrestricted dependence.
    for n in range(2, 10):
        for m in range(1, n):
            assignments = list(combinations(range(n), m))
            for types in combinations_with_replacement(range(4), n):
                errors = 0
                for chosen in assignments:
                    a = sum(types[i] & 1 for i in chosen)
                    b = sum(v >> 1 for i, v in enumerate(types) if i not in chosen)
                    limit = bounds.overlap(n, m, a, b, 1)
                    yes = sum(types[i] == 3 for i in chosen)
                    no = types.count(3) - yes
                    errors += int(
                        limit["offered"] > yes
                        or limit["controls"] > no
                        or limit["total"] > types.count(3)
                    )
                assert 20 * errors <= len(assignments)


def direct_margin(n, m, x, tests):
    # Count subsets of the population with the event, keeping observed indices fixed.
    for k in range(x, n + 1):
        den = comb(n, k)
        tail = sum(comb(m, j) * comb(n - m, k - j) for j in range(x, min(k, m) + 1))
        if tail * 40 * tests > den:
            return k
    raise AssertionError


def test_all_published_limits():
    data = load("bounds")
    assert data["comparisons"] == 165
    for g in data["groups"].values():
        n, m = g["n"], g["m"]
        for table in g["bounds"].values():
            for result in table.values():
                x, y = result["cells"]
                for label, t in [("individual", 1), ("simultaneous", 165)]:
                    a = direct_margin(n, m, x, t)
                    b = direct_margin(n, n - m, y, t)
                    lim = result[label]
                    assert lim["margin_a"] == a and lim["margin_b"] == b
                    assert lim["total"] == max(0, x + b - y - m) + max(
                        0, y + a - x - n + m
                    )


def test_time_scan():
    rows = [
        ("a", 1, {}, 5),
        ("a", 0, {}, 5),
        ("a", 1, {}, 10),
        ("b", 1, {}, 120),
        ("b", 0, {}, float("inf")),
    ]
    _, unit, _, grid, _ = curve.prepare(rows)
    assert [x[0] for x in grid] == [5, 10, 120]
    for i, j in product(combinations(range(3), 2), [3, 4]):
        a = [int(x in i or x == j) for x in range(5)]
        expected = max(
            abs(
                sum(
                    Fraction(a[x]) - (Fraction(2, 3) if x < 3 else Fraction(1, 2))
                    for x, r in enumerate(rows)
                    if r[3] <= t
                )
            )
            for t in (5, 10, 120)
        )
        assert curve.maximum(grid, a, unit) == expected * unit
    assert curve.sweep(rows, 14, 40) == curve.sweep(rows, 14, 40)


def test_join_and_crosschecks():
    records = analysis.read()
    g = analysis.panels(records)
    assert len(records) == 470
    assert sum(r["complete"] for r in records) == 469
    assert sum(r["agree"] for r in records) == 467
    assert sum(r["agree"] for r in records if r["study"] == "confirm") == 175
    assert [
        sum(d["rapid"] for _, a, d, _ in g["pooled"] if a == v) for v in [1, 0]
    ] == [114, 126]
    assert [sum(d["rapid"] for _, a, d, _ in g["live"] if a == v) for v in [1, 0]] == [
        43,
        42,
    ]
    for group in analysis.strata(g["live"]):
        assert sorted(row[1] for row in group) == [0, 1]


def test_exhaustive_pair_swaps():
    rows = analysis.panels(analysis.read())["live"]
    for name in ("word", "other", "literal", "rapid"):
        pairs = analysis.strata(rows)
        x = sum(g[0][2][name] != g[1][2][name] for g in pairs)
        v = analysis.exact(rows, name)
        d = abs(v["arms"][0][0] - v["arms"][1][0])
        assert Fraction(*v["tail"]) == Fraction(
            sum(comb(x, i) for i in range(x + 1) if abs(2 * i - x) >= d), 2**x
        )


def test_stress_bounds():
    d = load("bounds")
    for word, v in d["sensitivity"].items():
        assert len(v["omit"]) == 15
        for entry in v["omit"].values():
            n, m, x, y = entry["counts"]
            assert entry["lower"] == max(
                0, direct_margin(n, m, x, 165) + direct_margin(n, n - m, y, 165) - n
            )
        errors = v["error_curve"]
        assert errors[-1] == 0 and all(errors[:-1])
        assert errors == sorted(errors, reverse=True)
        g = d["groups"]["same_file"]
        x, y = g["bounds"][word]["rapid_no_check"]["cells"]
        for j, e in enumerate(errors):
            assert e == min(
                max(
                    0,
                    direct_margin(151, 75, x - i, 165)
                    + direct_margin(151, 76, y - j + i, 165)
                    - 151,
                )
                for i in range(j + 1)
            )


def test_published_signed_estimands():
    for label in ("pooled", "live", "sol", "confirm", "replication"):
        table = load("tests")[label]
        for kind in ("raw", "weighted"):
            assert (
                abs(table["word"][kind] - table["rapid"][kind] - table["signed"][kind])
                < 1e-12
            )
    assert analysis.report(analysis.read()) == load("tests")
