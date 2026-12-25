from itertools import product

from . import controls, menus, rollback, transfer


def exhaustive(table, g):
    values = [g[0]]
    for a in menus.ARMS:
        for policy in product((*menus.ARMS, None), repeat=3):
            total = 0
            for k, p in table[a, 0][2].items():
                if not k or policy[k - 1] is None:
                    total += p * g[k]
                else:
                    for j, q in table[policy[k - 1], k][2].items():
                        total += p * q * g[j or k]
            values.append(total)
    return max(values)


def covariance(case, table, a, b):
    # Sum pass/fail pairs directly. This formula has no backup grades.
    strata = [[] for _ in range(4)]
    for k in range(1, 4):
        for j, q in table[b, k][2].items():
            f = j or k
            strata[k if j else 0].append(
                (table[a, 0][2][k] * q, case["grades"][f], case["passing"][f])
            )
    total = 0
    for rows in strata:
        mass = sum(p for p, _, _ in rows)
        if mass:
            total += (
                sum(
                    p * q * (x - y)
                    for p, x, passed in rows
                    if passed
                    for q, y, other in rows
                    if not other
                )
                / mass
            )
    return total


def test_controls():
    costs = menus.read("causal/costs.json")
    count = 0
    for (_, task, i), _, case, table, _ in menus.states():
        panels = [case]
        if task in ("bpp", "tsp"):
            rows = [
                (r[-3], r[-2]) if task == "tsp" else (r[-2], r[-1]) for r in costs[task]
            ]
            panels.append(dict(case, grades=transfer.grades(task, i, rows)))
        for c in panels:
            count += 1
            val = controls.stop(c, table)
            assert abs(val - exhaustive(table, c["grades"])) < 1e-12
            bounds, schedules = rollback.compare(c, table)
            assert val + 1e-12 >= max(c["grades"][0], bounds["ordinary_ceiling"])
            for a, b in menus.SCHEDULES:
                ref = schedules[a + "/" + b]
                d = controls.match(c, table, a, b)
                assert abs(ref["original"] - d["base"]) < 1e-12
                assert abs(ref["protected"] - d["base"] - d["selected_gain"]) < 1e-12
                assert abs(ref["changed"] - d["rate"]) < 1e-12
                assert abs(d["selection"] - covariance(c, table, a, b)) < 1e-12
    assert count == 512
