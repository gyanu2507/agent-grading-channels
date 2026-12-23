import itertools
from statistics import mean

from grid.confirm.sensitivity import calculate, report


def test_enumerate():
    sample = [("p", "one", a, y) for a, y in [(1, 1), (0, 0), (0, 1)]] + [
        ("p", "two", a, y) for a, y in [(1, 1), (1, 1), (0, 0), (0, 0)]
    ]
    dist = [
        int(i != 1) + sum(j < 2 for j in v)
        for i in range(3)
        for v in itertools.combinations(range(4), 2)
    ]
    mu = mean(dist)
    result = calculate(sample)
    assert result["variable_cells"] == 2
    assert result["exact_p"] == sum(abs(k - mu) >= abs(3 - mu) for k in dist) / len(
        dist
    )
    assert result["conditional_distribution"] == {
        str(k): dist.count(k) / len(dist) for k in set(dist)
    }


def test_crosscheck():
    result = report()
    assert result["new"]["variable_cells"] == 4
    assert result["new"]["covered"] == 175
    assert result["both_sol"]["n"] == 244
