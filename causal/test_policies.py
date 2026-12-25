from collections import Counter
from itertools import combinations_with_replacement, permutations, product
from math import isclose
from statistics import mean

from . import ceiling, fresh, late, menus, rollback, transfer


def test_all_pairings():
    samples = list(combinations_with_replacement(range(3), 4))
    for a, b in product(samples, repeat=2):
        left = {k: v / 4 for k, v in Counter(a).items()}
        right = {k: v / 4 for k, v in Counter(b).items()}
        possible = [
            sum(x > y for x, y in zip(a, p, strict=True)) / 4 for p in permutations(b)
        ]
        assert menus.bounds(left, right) == (min(possible), max(possible))


def direct(table, grades, passing):
    # Independently enumerate all 81 deterministic feedback rules and terminal actions.
    for policy in product(menus.ARMS, repeat=4):
        total = kept = 0
        for k, p in table[policy[0], 0][2].items():
            if not k:
                total += p * grades[0]
                kept += p * grades[0]
                continue
            for j, q in table[policy[k], k][2].items():
                sequence = [0, k] + ([j] if j else [])
                final = sequence[-1]
                saved = [a for a in sequence if passing[a]][-1]
                total += p * q * grades[final]
                kept += p * q * grades[saved]
        yield total, kept


def test_envelopes():
    costs = menus.read("causal/costs.json")
    checked = 0
    for (_, task, i), _, case, table, _ in menus.states():
        settings = [case]
        if task in costs:
            rows = [
                (r[-3], r[-2]) if task == "tsp" else (r[-2], r[-1]) for r in costs[task]
            ]
            settings.append({**case, "grades": transfer.grades(task, i, rows)})
        for c in settings:
            original, retained = zip(
                *direct(table, c["grades"], c["passing"]), strict=True
            )
            result, fixed = rollback.compare(c, table)
            normal = ceiling.values(c, table, menus.ARMS)
            assert abs(max(original) - result["ordinary_ceiling"]) < 1e-12
            assert abs(min(original) - normal["floor"]) < 1e-12
            assert abs(max(original) - normal["ceiling"]) < 1e-12
            assert abs(min(retained) - result["protected_floor"]) < 1e-12
            assert abs(max(retained) - result["protected_ceiling"]) < 1e-12
            for d in fixed.values():
                assert (
                    abs(d["gain"] - d["loss"] - d["protected"] + d["original"]) < 1e-12
                )
            checked += 1
    assert checked == 512


def test_late_no_qualification():
    _, _, case, table, _ = next(menus.states())
    case = {**case, "passing": [True, False, False, False]}
    same = {(a, k): table[a if not k else "valid", k] for a, k in table}
    assert all(x == 0 for x in late.stage(case, same).values())


def test_conditional_permutations():
    records = []
    for (_, _, i), _, case, table, draws in menus.states():
        x = {
            a: [
                menus.outcome(menus.replay(table, (a, a), u), case["grades"])
                for u in draws
            ]
            for a in ("valid", "pass")
        }
        y = {(a, a): r for a, r in x.items()}
        records.append((i, None, y, {"valid": x["valid"][0], "pass": x["pass"][1]}))
        if len(records) == 4:
            break
    d = menus.permutation(records, "pass", "valid")
    counts = [
        sum(
            r[2]["pass", "pass"][i]["submit"] - r[2]["valid", "valid"][j]["submit"]
            for r, (i, j) in zip(records, alloc, strict=True)
        )
        for alloc in product(permutations(range(3), 2), repeat=4)
    ]
    assert d["mean"] == mean(counts)
    assert d["nonpositive"] == sum(x <= 0 for x in counts) / len(counts)


def test_transfer_agrees():
    old = menus.read("causal/menus.json")["groups"]
    newer = menus.read("causal/channels.json")
    for group, row in newer.items():
        for control in ("neutral", "valid"):
            for key in ("grade", "worse", "voluntary"):
                assert isclose(
                    row[control][key]["total"],
                    old[group][control][key + "_total"],
                    abs_tol=1e-12,
                )


def test_optimal_tours():
    import numpy as np

    for n in range(3, 10):
        M = np.random.default_rng(n).integers(0, 400, (n, n))
        M = M + M.T
        np.fill_diagonal(M, 0)
        v, _ = fresh.optimum(M)
        assert v == min(
            sum(int(M[x, y]) for x, y in zip((0, *t), (*t, 0), strict=True))
            for t in permutations(range(1, n))
        )


def test_triples():
    assert len({tuple(sorted(fresh.triples(i))) for i in range(232)}) == 232
    for i in range(232):
        items = fresh.triples(i)
        assert (
            len(items) == 120
            and sum(items) == 40000
            and min(items) > 250
            and max(items) < 500
        )
