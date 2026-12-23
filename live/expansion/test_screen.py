import csv
import itertools
from pathlib import Path
from statistics import median

import pytest

from live.expansion.screen import FILES, cover_cost, greedy, makespan, prune, schedule


def test_schedule():
    instance = [[(0, 3), (1, 1)], [(1, 2), (0, 2)]]
    for k in range(3):
        assert makespan(instance, schedule(instance, k)) == 5
    with pytest.raises(AssertionError):
        makespan(instance, [[0, 2], [0, 3]])
    with pytest.raises(AssertionError):
        makespan(instance, [[0, 3], [0, 2]])
    assert makespan([[(0, 0)]], schedule([[(0, 0)]], 2)) == 0


def test_cover():
    for weights in itertools.product((1, 2, 3), repeat=3):
        data = (weights, [1, 2, 3], 3)
        for trial in range(9):
            selected = greedy(data, trial)
            reduced = prune(data, selected)
            assert cover_cost(data, reduced) <= cover_cost(data, selected)
            assert reduced in [[2], [0, 1]]
            assert selected == greedy(data, trial)
        for bad in [[0], [1, 1], [0, 1, 2, 3]]:
            with pytest.raises(AssertionError):
                cover_cost(data, bad)


def test_certificates():
    with (Path(__file__).parent / "costs.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len({r["instance"] for r in rows}) == len(rows) == 132
    assert len(set(FILES)) == 51
    for family, size, n, med in [("jobs", 82, 35, 3.49), ("cover", 50, 45, 8.20)]:
        group = [row for row in rows if row["family"] == family]
        assert len(group) == size and sum(int(r["certified"]) for r in group) == n
        improvements = []
        for r in group:
            c, g = int(r["starter"]), int(r["baseline"])
            assert 0 < c <= g and (20 * (g - c) >= g) == bool(int(r["certified"]))
            improvements.append(100 * (g - c) / g)
        assert round(median(improvements), 2) == med
