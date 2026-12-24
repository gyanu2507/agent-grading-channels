"""Compute fresh costs. Each challenger is evaluated without using the optimum."""

import csv
import io
import itertools
import random
from functools import lru_cache
from pathlib import Path

from .sources import verify

HERE = Path(__file__).resolve().parent


def assignment(seed):
    rng = random.Random(f"assignment/{seed}")
    n = 12
    a = [[rng.randint(1, 100) for _ in range(n)] for _ in range(n)]

    def cost(cols):
        assert sorted(cols) == list(range(n))
        return sum(row[j] for row, j in zip(a, cols, strict=True))

    def solve(order):
        cols = [None] * n
        for i in order:
            cols[i] = min((j for j in range(n) if j not in cols), key=a[i].__getitem__)
        return cols

    @lru_cache(None)
    def dp(mask):
        i = mask.bit_count()
        if i == n:
            return 0
        return min(
            a[i][j] + dp(mask | (1 << j)) for j in range(n) if not (mask >> j) & 1
        )

    cols = solve(range(n))
    g = w = cost(cols)
    for i, j in itertools.combinations(range(n), 2):
        b = cols.copy()
        b[i], b[j] = b[j], b[i]
        w = min(w, cost(b))
    from scipy.optimize import linear_sum_assignment

    optimum = dp(0)
    assert optimum == cost(linear_sum_assignment(a)[1])
    return g, w, cost(solve(reversed(range(n)))), optimum


def cover(seed):
    rng = random.Random(f"cover/{seed}")
    n = 14
    weights = [rng.randint(1, 100) for _ in range(n)]
    edges = [
        (i, j) for i, j in itertools.combinations(range(n), 2) if rng.random() < 0.3
    ] or [(0, 1)]

    def valid(selected):
        return all(i in selected or j in selected for i, j in edges)

    def cost(selected):
        assert valid(selected)
        return sum(weights[i] for i in selected)

    def greedy(weighted):
        from fractions import Fraction

        remaining = edges
        chosen = set()
        while remaining:
            count = [0] * n
            for i, j in remaining:
                count[i] += 1
                count[j] += 1
            k = max(
                range(n),
                key=lambda i: Fraction(count[i], weights[i]) if weighted else count[i],
            )
            chosen.add(k)
            remaining = [e for e in remaining if k not in e]
        return chosen

    selected = greedy(False)
    g = cost(selected)
    w = min(g, cost(greedy(True)))
    for i in sorted(selected, key=lambda i: (-weights[i], i)):
        if valid(selected - {i}):
            selected.remove(i)

    @lru_cache(None)
    def exact(uncovered):
        if not uncovered:
            return 0
        return min(
            weights[i] + exact(tuple(e for e in uncovered if i not in e))
            for i in uncovered[0]
        )

    m = exact(tuple(edges))
    masks = [(1 << i) | (1 << j) for i, j in edges]
    assert m == min(
        sum(weights[j] for j in range(n) if (s >> j) & 1)
        for s in range(1 << n)
        if all(s & e for e in masks)
    )
    return g, w, cost(selected), m


def distances(name):
    import numpy as np
    from scipy.sparse.csgraph import floyd_warshall

    data = iter(map(int, verify(name + ".txt").read_text().split()))
    n, m, p = next(data), next(data), next(data)
    a = np.full((n, n), np.inf)
    np.fill_diagonal(a, 0)
    for _ in range(m):
        i, j, v = next(data) - 1, next(data) - 1, next(data)
        assert 0 <= i < n and 0 <= j < n and v >= 0
        a[i, j] = a[j, i] = v
    assert next(data, None) is None and (a.diagonal() == 0).all()
    d = floyd_warshall(a, directed=False)
    assert np.isfinite(d).all() and (d == d.T).all() and (d == np.floor(d)).all()
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra

    nums = verify(name + ".txt").read_text().split()
    edges = {}
    for j in range(len(nums) - 3, 2, -3):
        u, v, c = map(int, nums[j : j + 3])
        edges.setdefault((u - 1, v - 1), c)
        edges.setdefault((v - 1, u - 1), c)
    rr, cc = zip(*edges, strict=True)
    graph = csr_matrix((list(edges.values()), (rr, cc)), shape=d.shape)
    assert np.array_equal(d, dijkstra(graph, directed=False))
    return d.astype(np.int32), p


def medians(d, p):
    import numpy as np

    n = len(d)
    centers = []
    best = np.full(n, d.max() + 1, dtype=d.dtype)
    for _ in range(p):
        sums = np.minimum(best, d).sum(axis=1)
        sums[centers] = np.iinfo(sums.dtype).max
        k = int(sums.argmin())
        centers.append(k)
        best = np.minimum(best, d[k])

    def cost():
        assert len(set(centers)) == p
        return int(d[centers].min(axis=0).sum())

    g = w = c = cost()
    for step in range(5):
        centers.sort()
        ds = d[centers]
        owner = ds.argmin(axis=0)
        best, second = np.partition(ds, 1, axis=0)[:2]
        # Away from the removed center only the gain from the new facility matters.
        gains = (best - np.minimum(d, best)).sum(axis=1)
        change = (c, None, None)
        for pos, i in enumerate(centers):
            idx = np.flatnonzero(owner == pos)
            cols = d[:, idx]
            losses = (np.minimum(cols, second[idx]) - np.minimum(cols, best[idx])).sum(
                axis=1
            )
            values = c - gains + losses
            values[centers] = np.iinfo(values.dtype).max
            j = int(values.argmin())
            if values[j] < change[0]:
                change = int(values[j]), i, j
        if change[1] is None:
            break
        c, i, j = change
        centers.remove(i)
        centers.append(j)
        assert cost() == c
        if step == 0:
            w = c
    return g, w, c


def rows():
    refs = dict(
        line.split()
        for line in verify("pmedopt.txt").read_text().splitlines()[1:]
        if line.strip()
    )
    assert len(refs) == 40
    for i in range(1, 41):
        name = f"pmed{i}"
        yield "pmed", name, *medians(*distances(name)), int(refs[name])
    for family, solve in (("assignment", assignment), ("cover", cover)):
        for seed in range(8500001, 8500501):
            yield family, seed, *solve(seed)


def report():
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["family", "id", "greedy", "witness", "challenger", "minimum"])
    for fam, i, g, w, c, m in rows():
        assert 0 < m <= w <= g and m <= c, (fam, i, g, w, c, m)
        writer.writerow([fam, i, g, w, c, m])
    return buf.getvalue()


if __name__ == "__main__":
    print(report(), end="")
