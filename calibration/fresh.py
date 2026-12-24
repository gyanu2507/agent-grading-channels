"""Generate matched deterministic move streams without giving solvers the optima."""

import json
import random
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "grid/jobs/cal24"


def words(name):
    return (CACHE / name).read_text().split()


def scaled(s):
    x = Decimal(s) * 100000
    assert x == int(x)
    return int(x)


def schedule(n):
    family = f"wt{n}"
    unknown = {40: {19}, 50: {11, 12, 14, 19, 36, 44, 66, 87, 88, 111}}[n]
    data = list(map(int, words(family + ".txt")))
    refs = list(map(int, words(f"wtopt{n}.txt")))
    assert len(data) == 375 * n and len(refs) == 125
    for i, r in enumerate(refs, 1):
        s = (i - 1) * 3 * n
        p, w, d = [data[s + j * n : s + (j + 1) * n] for j in range(3)]

        def cost(order, p=p, w=w, d=d):
            assert sorted(order) == list(range(n))
            t = 0
            y = 1
            for j in order:
                t += p[j]
                y += w[j] * max(t - d[j], 0)
            return y

        yield (
            str(i),
            sorted(range(n), key=d.__getitem__),
            cost,
            (1 if i in unknown else r + 1),
            r + 1,
        )


def qap():
    names = sorted(
        [p.stem for p in CACHE.glob("nug[123][0-9]*.dat")],
        key=lambda p: (int(p[3:5]), p),
    )
    assert len(names) == 15
    for name in names:
        n, *values = map(int, words(name + ".dat"))
        m, r, *order = map(int, words(name + ".sln"))
        assert n == m and 12 <= n <= 30 and len(values) == 2 * n * n
        a, b = values[: n * n], values[n * n :]

        def cost(x, n=n, a=a, b=b):
            assert sorted(x) == list(range(n))
            return sum(f * b[n * x[k // n] + x[k % n]] for k, f in enumerate(a) if f)

        direct = [j - 1 for j in order]
        assert sorted(direct) == list(range(n))
        # The mirror stores nug30 in the reverse assignment convention.
        assert (
            cost([direct.index(i) for i in range(n)] if name == "nug30" else direct)
            == r
        )
        yield name, list(range(n)), cost, 1, r


def warehouse():
    import numpy as np

    refs = words("uncapopt.txt")[5:]
    assert len(refs) == 30
    for name, ref in zip(*[iter(refs)] * 2, strict=True):
        it = iter(words(name + ".txt"))
        m, n = int(next(it)), int(next(it))
        fixed = []
        for _ in range(m):
            next(it)
            fixed.append(scaled(next(it)))
        matrix = []
        for _ in range(n):
            assert int(next(it)) >= 0
            matrix.append([scaled(next(it)) for i in range(m)])
        assert next(it, None) is None
        a = np.array(matrix, dtype=np.int64).T.copy()

        def cost(x, a=a, fixed=fixed, m=m):
            assert len(x) == m and set(x) <= {0, 1} and any(x)
            return sum(y * z for y, z in zip(fixed, x)) + int(
                a[np.nonzero(x)[0]].min(axis=0).sum()
            )

        x = [0] * m
        while sum(x) < m:
            moves = [(cost(x[:i] + [1] + x[i + 1 :]), i) for i in range(m) if not x[i]]
            best, i = min(moves)
            if any(x) and cost(x) <= best:
                break
            x[i] = 1
        r = scaled(ref)
        yield name, x, cost, r - 100, r + 100


def stream(family, name, x, cost, arm, budget):
    rng = random.Random(f"{family}/{name}/{arm}")
    x = x.copy()
    v = cost(x)
    values = []
    moves = []
    for j in range(1, budget + 1):
        y = x.copy()
        if family == "warehouse":
            ix = rng.sample(range(len(y)), 1 if arm == "calibration" else 2)
            for i in ix:
                y[i] ^= 1
        else:
            i, h = rng.sample(range(len(y)), 2)
            if arm == "calibration":
                y[i], y[h] = y[h], y[i]
            else:
                y.insert(h, y.pop(i))
        if any(y) and (c := cost(y)) < v:
            x, v = y, c
            moves.append([j, v, x])
        if j % 16 == 0:
            values.append(v)
    return values, moves


def generate(family):
    items = (
        warehouse()
        if family == "warehouse"
        else qap()
        if family == "qap"
        else schedule(int(family[2:]))
    )
    for name, x, cost, lo, hi in items:
        g = cost(x)
        stream1, proof1 = stream(family, name, x, cost, "calibration", 320)
        stream2, proof2 = stream(family, name, x, cost, "challenger", 64)
        assert lo <= min(g, *stream1, *stream2)
        yield {
            "family": family,
            "name": name,
            "g": g,
            "lower": lo,
            "upper": min(hi, g),
            "reference_hi": hi,
            "cal": stream1,
            "challenger": stream2[-1],
            "baseline": x,
            "changes": [proof1, proof2],
        }


if __name__ == "__main__":
    for row in generate(sys.argv[1]):
        print(json.dumps(row, separators=(",", ":")))
