"""Compare integer calculations with direct assignment enumeration."""

from collections import Counter
from itertools import combinations
from math import comb

from .free import margin
from .invert import feasible, interval, tail


def schedules(n):
    for k in range(n + 1):
        for up in range(n - k + 1):
            for down in range(n - k - up + 1):
                yield (
                    k,
                    k + up,
                    k + down,
                    [(1, 1)] * k
                    + [(1, 0)] * up
                    + [(0, 1)] * down
                    + [(0, 0)] * (n - up - down - k),
                )


def outcomes(pop, m):
    return Counter(
        (sum(pop[i][0] for i in S), sum(r[1] for j, r in enumerate(pop) if j not in S))
        for S in combinations(range(len(pop)), m)
    )


def test_tail_and_feasibility():
    for n in range(2, 9):
        for m in range(1, n):
            for k, t, c, pop in schedules(n):
                d = outcomes(pop, m)

                def dev(x, y, n=n, m=m, t=t, c=c):
                    return abs(n * ((n - m) * x - m * y) - m * (n - m) * (t - c))

                for a in range(m + 1):
                    for b in range(n - m + 1):
                        assert feasible(n, m, a, b, t, c, k) == ((a, b) in d)
                        if (a, b) in d:
                            assert tail(n, m, a, b, t, c, k) == sum(
                                count
                                for (x, y), count in d.items()
                                if dev(x, y) >= dev(a, b)
                            )


def test_binary_coverage():
    n = 10
    for m in [3, 5, 7]:
        intervals = {}
        for a in range(m + 1):
            for b in range(n - m + 1):
                d = interval(n, m, a, b)
                intervals[a, b] = (d["lower"]["delta"], d["upper"]["delta"])
        for _, t, c, pop in schedules(n):
            miss = 0
            for (a, b), count in outcomes(pop, m).items():
                left, right = intervals[a, b]
                if not left <= t - c <= right:
                    miss += count
            assert 20 * miss <= comb(n, m)


def test_margin_by_exhaustion():
    for n in range(2, 16):
        for m in range(1, n):
            for y in range(m + 1):
                good = []
                for total in range(n + 1):
                    counts = [
                        comb(total, k) * comb(n - total, m - k) for k in range(m + 1)
                    ]
                    if min(sum(counts[: y + 1]), sum(counts[y:])) * 80 > comb(n, m):
                        good.append(total)
                assert margin(n, m, y) == (min(good), max(good))
