"""Small independent checks of the external transfer calculation."""

import itertools
import random
from fractions import Fraction

import pytest

from . import regenerate as build
from . import summarize as stats


def test_all_small_panels():
    for n in range(5, 10):
        for b in range(n + 1):
            for required in range(1, 6):
                failed = sum(
                    sum(i >= b for i in seq) < required
                    for seq in itertools.combinations(range(n), 5)
                )
                assert stats.panels(n, b, required) == failed
    with pytest.raises(ValueError):
        stats.panels(4, 1, 4)


def test_cost_bands():
    for i in range(1, 101):
        for m in range(1, i + 1):
            room = 1 - Fraction(m, i)
            actual = build.band(m, i)
            assert (actual == "tie") == (room == 0)
            assert (actual == "below_one") == (0 < room < Fraction(1, 100))
            assert (actual == "one_to_five") == (
                Fraction(1, 100) <= room < Fraction(1, 20)
            )
            assert (actual == "at_least_five") == (room >= Fraction(1, 20))


def test_exact_half_rounding():
    points = [(Fraction(x), Fraction(0)) for x in ("0", "0.4999", "0.5", "1.5", "2")]
    incident = [0] * len(points)
    matrix = build.matrix(points, incident)
    assert matrix[0].tolist() == [0, 0, 1, 2, 2]
    assert incident == [2, 0, 2, 2, 2]


def test_nearest_and_improvement():
    rng = random.Random(73858)
    for n in range(4, 11):
        for _ in range(5):
            p = [(rng.randrange(15), rng.randrange(15)) for _ in range(n)]
            d = build.matrix(p)
            route = build.nearest(d)
            for j, k in enumerate(route[1:], 1):
                last = route[j - 1]
                assert (d[last, k], k) == min((d[last, z], z) for z in route[j:])

            def cost(path, d=d):
                return sum(
                    d[j, k] for j, k in zip(path, path[1:] + path[:1], strict=True)
                )

            answer = build.improve(route, d)
            while True:
                options = [route]
                for i, j in itertools.combinations(range(n), 2):
                    options.append(
                        route[: i + 1] + route[i + 1 : j + 1][::-1] + route[j + 1 :]
                    )
                next_path = min(options, key=cost)
                if next_path == route:
                    break
                route = next_path
            assert answer == route
            assert build.tour_cost(answer, p, d) == cost(route)
    with pytest.raises(AssertionError):
        build.tour_cost([0] * n, p, d)


def test_packing():
    w = [6, 7, 4, 1, 3]
    bins = build.first_fit(w, 10, range(5))
    assert bins == [[0, 2], [1, 3], [4]]
    assert build.pack_cost(bins, w, 10) == 3
    for bad in ([[0, 1], [2, 3, 4]], [[0, 2], [1, 3]], [[0, 2], [1, 3], [3, 4]]):
        with pytest.raises(AssertionError):
            build.pack_cost(bad, w, 10)


def test_fixed_counts():
    report = stats.report()
    for group, first, other, moved in (
        ("TSP", [0, 0, 0, 0, 0], [30, 3, 0, 0, 30], (30, 0)),
        ("T", [0] * 5, [0] * 5, (0, 0)),
        ("U", [80, 26, 6, 0, 80], [31, 0, 0, 0, 31], (0, 49)),
        ("packing", [80, 26, 6, 0, 80], [31, 0, 0, 0, 31], (0, 49)),
    ):
        row = report[group]
        assert (row["newly_blocked"], row["newly_feasible"]) == moved
        for name, expected in (("baseline", first), ("alternative", other)):
            assert [r["blocked_inputs"] for r in row[name].values()] == expected
    assert report["TSP"]["alternative"]["original"]["blocked_sets"] == 1895256
    assert report["packing"]["baseline"]["original"]["blocked_sets"] == 796344016


def test_source_integrity(tmp_path):
    (tmp_path / "tsp.tar.gz").write_text("changed")
    with pytest.raises(ValueError, match="checksum"):
        build.sources(tmp_path)
    bad = tmp_path / "counts.csv"
    source = (stats.HERE / "counts.csv").read_text().splitlines()
    for values in (source[:-1], source + [source[-1]]):
        bad.write_text("\n".join(values) + "\n")
        with pytest.raises(ValueError):
            stats.report(bad)
