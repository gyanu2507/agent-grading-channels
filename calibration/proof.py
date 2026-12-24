"""Independent exact checks for the five-point decisions. Only discovery needs SciPy."""

import json
import sys
from functools import lru_cache

from .fresh import HERE, scaled, words


def locations(name):
    a = iter(words(name + ".txt"))
    m, n = int(next(a)), int(next(a))
    costs = []
    for _ in range(m):
        next(a)
        costs.append(scaled(next(a)))
    rows = []
    for _ in range(n):
        next(a)
        rows.append([scaled(next(a)) for _ in range(m)])
    assert next(a, None) is None
    return costs, rows


def dual(f, c, y):
    assert all(type(x) == int for x in y) and len(c) == len(y)
    return sum(y) - sum(
        max(0, sum(max(0, v - row[i]) for v, row in zip(y, c, strict=True)) - fee)
        for i, fee in enumerate(f)
    )


def find_prices(f, c, g):
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix

    n, m = len(c), len(f)
    for h in sorted({min(m, k) for k in (6, 12, 24, 48, m)}):
        edges = np.argsort(np.array(c), axis=1)[:, :h].flatten()
        clients = np.repeat(np.arange(n), h)
        ix = np.arange(len(edges))
        eq = coo_matrix((np.ones(len(ix)), (clients, ix + m)), shape=(n, m + len(ix)))
        ub = coo_matrix(
            (
                np.tile([1.0, -1.0], len(ix)),
                (np.repeat(ix, 2), np.column_stack([ix + m, edges]).flatten()),
            ),
            shape=(len(ix), m + len(ix)),
        )
        result = linprog(
            np.r_[f, np.array(c)[clients, edges]] / 1e5,
            A_ub=ub,
            b_ub=np.zeros(len(ix)),
            A_eq=eq,
            b_eq=np.ones(n),
            method="highs",
        )
        assert result.success
        y = [round(float(x) * 1e5) for x in result.eqlin.marginals]
        bound = dual(f, c, y)
        if 20 * bound > 19 * g:
            return y
    raise ValueError((g, bound))


def jobs(family, key):
    n = int(family[2:])
    i = (int(key) - 1) * 3 * n
    v = list(map(int, words(family + ".txt")[i : i + 3 * n]))
    return v[:n], v[n : 2 * n], v[2 * n :]


def tardy(p, w, d, order):
    assert sorted(order) == list(range(len(p)))
    elapsed = 0
    loss = 1
    for i in order:
        elapsed += p[i]
        if elapsed > d[i]:
            loss += w[i] * (elapsed - d[i])
    return loss


def backward(p, w, d, limit):
    @lru_cache(None)
    def solve(items, budget):
        if budget < 0:
            return None
        if not items:
            return ()
        t = sum(p[i] for i in items)
        candidates = sorted((w[i] * max(0, t - d[i]), i) for i in items)
        for penalty, i in candidates:
            if penalty > budget:
                break
            order = solve(tuple(j for j in items if j != i), budget - penalty)
            if order is not None:
                return (*order, i)
            if not penalty:
                break
        return None

    result = solve(tuple(range(len(p))), limit - 1)
    return result, solve.cache_info().currsize


def qvalue(name, perm):
    n, *data = map(int, words(name + ".dat"))
    assert sorted(perm) == list(range(n)) and len(data) == 2 * n * n
    return sum(
        data[n * i + j] * data[n * n + n * perm[i] + perm[j]]
        for i in range(n)
        for j in range(n)
    )


def run(generate=False):
    prices = {} if generate else json.loads((HERE / "prices.json").read_text())
    report = {}
    for r in map(json.loads, (HERE / "streams.jsonl").read_text().splitlines()):
        name, f, g, x = r["name"], r["family"], r["g"], r["baseline"]
        limit = 19 * g // 20
        if f == "warehouse":
            fixed, c = locations(name)

            def warehouse_cost(opened, fixed=fixed, c=c):
                assert (
                    len(opened) == len(fixed) and set(opened) <= {0, 1} and any(opened)
                )
                return sum(y for y, b in zip(fixed, opened) if b) + sum(
                    min(z for z, b in zip(row, opened) if b) for row in c
                )

            assert warehouse_cost(x) == g
            for path in r["changes"]:
                for _, cost, plan in path:
                    assert warehouse_cost(plan) == cost
            if generate:
                prices[name] = find_prices(fixed, c, g)
            v = dual(fixed, c, prices[name])
            assert limit < v <= min(r["cal"][-1], r["challenger"])
            ans = {"feasible": False, "dual": v}
        elif f == "qap":
            assert qvalue(name, x) == g
            for path in r["changes"]:
                for _, cost, plan in path:
                    assert qvalue(name, plan) == cost
            n, v, *q = map(int, words(name + ".sln"))
            q = [i - 1 for i in q]
            if name == "nug30":
                q = [q.index(i) for i in range(n)]
            assert qvalue(name, q) == v <= limit
            ans = {"feasible": True, "solution": q}
        else:
            data = jobs(f, name)
            assert tardy(*data, x) == g
            witness = None
            for path in r["changes"]:
                for _, cost, plan in path:
                    assert tardy(*data, plan) == cost
                    if cost <= limit:
                        witness = plan
            if witness is not None:
                ans = {"feasible": True, "stream": True}
            else:
                order, count = backward(*data, limit)
                if order is not None:
                    assert tardy(*data, order) <= limit
                ans = {
                    "feasible": order is not None,
                    "states": count,
                    "solution": order,
                }
        assert ans["feasible"] == (r["upper"] <= limit)
        if not ans["feasible"]:
            assert r["lower"] > limit
        report[f + "/" + name] = ans
    assert len(report) == 280
    if generate:
        (HERE / "prices.json").write_text(json.dumps(prices, sort_keys=True) + "\n")
    return report


if __name__ == "__main__":
    print(json.dumps(run("--find" in sys.argv), sort_keys=True, indent=2))
