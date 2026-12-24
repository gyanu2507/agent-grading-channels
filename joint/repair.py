"""Minimize the loss of required score gain under a shared move budget."""

import json
from fractions import Fraction as F
from itertools import product

from .grouping import data

TARGET = F(1, 20)
FLOOR = F(1, 100)
BUDGETS = (80, 160, 320, 640, 1600)


def menu(r, optimistic=False):
    g = r["g"]
    ref = min(r["upper"], r["cal"][-1], r["challenger"]) if optimistic else r["lower"]
    assert 0 < ref <= min(r["cal"][-1], r["challenger"]) <= g
    actions = []
    for arm, moves in enumerate(r["changes"]):
        last = 0
        cost = g
        for t, w, _ in moves:
            assert last < t <= (64 if arm else 320) and ref <= w < cost
            last, cost = t, w
            actions.append((arm, t, F(ref * (g - w), g * w)))
        assert cost == (r["challenger"] if arm else r["cal"][-1])
    return actions


def solve(menus, arms, floor=FLOOR, cap=320, budget=1600):
    if not 0 < floor <= TARGET or budget < 0 or cap < 0:
        raise ValueError("Require positive margins and nonnegative budgets")
    # State value is total relaxation, followed by the number of edited targets
    # and a reproducible witness. Unselected cases return the baseline.
    table = {(0, 0): (F(0), 0, ())}
    for index, options in enumerate(menus):
        nxt = table.copy()
        for a, t, gain in options:
            if a not in arms or t > cap or gain < floor:
                continue
            change = max(TARGET - gain, F(0))
            for (count, used), (loss, edits, plan) in table.items():
                if used + t > budget:
                    continue
                key = count + 1, used + t
                val = (
                    loss + change,
                    edits + (change > 0),
                    (*plan, (index, a, t, TARGET - change)),
                )
                if key not in nxt or val < nxt[key]:
                    nxt[key] = val
        table = {}
        best = {}
        for state in sorted(nxt):
            count = state[0]
            val = nxt[state]
            if count not in best or val[:2] < best[count]:
                table[state] = val
                best[count] = val[:2]
    return table


def choose(tables, k, budget):
    return min(
        (
            (loss, edits, t, plan)
            for table in tables
            for (count, t), (loss, edits, plan) in table.items()
            if count == k and t <= budget
        ),
        default=None,
    )


def receipt(answer):
    if answer is None:
        return None
    loss, edits, t, plan = answer
    return {
        "edits": edits,
        "moves": t,
        "loss": str(loss),
        "plan": [[j, a, n, str(m)] for j, a, n, m in plan],
    }


def main(rows):
    summary = {}
    receipts = []
    for z in range(0, len(rows), 5):
        group = rows[z : z + 5]
        record = {"series": group[0]["family"], "ids": [r["name"] for r in group]}
        for upper in (False, True):
            menus = [menu(r, upper) for r in group]
            single = [solve(menus, [a]) for a in (0, 1)]
            relaxed = [solve(menus, [0, 1])]
            capped = [solve(menus, [a], cap=64) for a in (0, 1)]
            for k, b in product((4, 5), BUDGETS):
                result = choose(single, k, b)
                loose = choose(relaxed, k, b)
                equal = choose(capped, k, b)
                key = f"{k}/{b}/" + ("upper" if upper else "lower")
                s = summary.setdefault(
                    key,
                    {
                        "common": 0,
                        "fixed": 0,
                        "mixed": 0,
                        "mixed_fixed": 0,
                        "capped": 0,
                        "unbudgeted_common": 0,
                        "edited_targets": 0,
                        "loss": F(0),
                    },
                )
                s["common"] += result is not None
                s["fixed"] += bool(result and result[0] == 0)
                s["mixed"] += loose is not None
                s["mixed_fixed"] += bool(loose and loose[0] == 0)
                s["capped"] += equal is not None
                s["unbudgeted_common"] += choose(single, k, 1600) is not None
                if result:
                    s["edited_targets"] += result[1]
                    s["loss"] += result[0]
                    assert loose and loose[:3] <= result[:3]
                if b == 320 and not upper:
                    record[str(k)] = receipt(result)
        receipts.append(record)
    for s in summary.values():
        s["loss_points"] = round(100 * float(s.pop("loss")), 7)
        s["blanket_loss_points"] = 20 * s["common"]
        assert s["fixed"] <= s["common"] <= s["unbudgeted_common"]
        assert s["capped"] <= s["common"] <= s["mixed"]
    return {"frontier": summary, "plans_at_320": receipts}


def resources(menus, limits, peak, k):
    """Solve a serial workload with multiple additive budgets and peak memory.

    Each action is (program, additive costs, peak memory, certified gain).
    All costs describe incremental overhead above a reserved baseline.
    """
    if (
        not limits
        or any(type(x) is not int or x < 0 for x in (*limits, peak))
        or not 1 <= k <= len(menus)
    ):
        raise ValueError("Invalid resource limits or quorum")
    programs = set()
    for options in menus:
        for program, usage, memory, gain in options:
            if len(usage) != len(limits) or any(
                type(x) is not int or x < 0 for x in (*usage, memory)
            ):
                raise ValueError("Invalid resource vector")
            programs.add(program)
    best = None
    for program in sorted(programs):
        states = {(0, (0,) * len(limits)): (F(0), 0, ())}
        for i, options in enumerate(menus):
            temp = states.copy()
            for j, (a, usage, memory, gain) in enumerate(options):
                if a != program or memory > peak or gain < FLOOR:
                    continue
                loss = max(F(0), TARGET - gain)
                for (hits, used), (total, edits, plan) in states.items():
                    spent = tuple(x + y for x, y in zip(used, usage, strict=True))
                    if hits == k or any(
                        x > y for x, y in zip(spent, limits, strict=True)
                    ):
                        continue
                    key = (hits + 1, spent)
                    value = (
                        total + loss,
                        edits + (loss > 0),
                        (*plan, (i, j, TARGET - loss)),
                    )
                    if key not in temp or value < temp[key]:
                        temp[key] = value
            states = temp
        for (hits, spent), (total, edits, plan) in states.items():
            if hits == k:
                proposal = (total, edits, spent, program, plan)
                if best is None or proposal < best:
                    best = proposal
    return best


if __name__ == "__main__":
    print(json.dumps(main(data()), indent=2, sort_keys=True))
