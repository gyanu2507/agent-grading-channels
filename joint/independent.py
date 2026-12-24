"""Second implementation. No imports from the study or its analysis packages."""

import csv
import hashlib
import json
import random
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAL = ROOT / "calibration"


def decision(g, c, lower):
    assert 0 < lower <= c <= g
    if Fraction(g - c, g) >= Fraction(1, 20):
        return True
    if Fraction(g - lower, g) < Fraction(1, 20):
        return False
    raise ValueError("Bounds straddle the target")


def read(path):
    with (ROOT / path).open() as f:
        return list(csv.DictReader(f))


def panels():
    matched = defaultdict(dict)
    bounds = json.loads((ROOT / "extensions/proofs/results.json").read_text())
    for r in read("paper/panels/panels.csv"):
        if r["split"] != "fresh":
            continue
        task, key = r["task"], r["input"]
        lo = 1
        if task == "codec" and key in bounds:
            lo = (bounds[key]["minimum_millibytes"] + 999) // 1000
        matched[task][int(key)] = decision(int(r["greedy"]), int(r["cost"]), lo)
    for r in read("paper/panels/matched-fit.csv"):
        c = int(r["verified_cost"])
        matched["fit"][int(r["seed"])] = decision(
            int(r["greedy_cost"]), c, c if r["full_search"] == "1" else 1
        )
    assert len(matched) == 8 and all(
        sorted(m) == list(range(7400001, 7400501)) for m in matched.values()
    )
    dev = defaultdict(list)
    for r in read("extensions/fresh.csv"):
        m = int(r["minimum"])
        dev[r["family"]].append(decision(int(r["greedy"]), m, m))
    held = defaultdict(list)
    rows = list(map(json.loads, (CAL / "streams.jsonl").read_text().splitlines()))
    for r in rows:
        held[r["family"]].append(decision(r["g"], r["upper"], r["lower"]))
    samples = {
        "matched": [[d[i] for i in sorted(d)] for d in matched.values()],
        "development": list(dev.values()),
        "held": list(held.values()),
    }
    out = {}
    baseline = json.loads((CAL / "ordering.json").read_text())
    for name, series in samples.items():
        out[name] = {}
        for k in (4, 5):
            observed = sum(
                sum(g[j : j + 5]) >= k for g in series for j in range(0, len(g), 5)
            )
            mean = Fraction(0)
            for g in series:
                n = len(g)
                assert n % 5 == 0
                r = sum(g)
                mean += Fraction(n * comb(r, 5), 5 * comb(n, 5))
                if k == 4:
                    mean += Fraction(n * (n - r) * comb(r, 4), 5 * comb(n, 5))
            assert observed == baseline[name][str(k)]["actual"]
            assert abs(float(mean) - baseline[name][str(k)]["uniform_mean"]) < 1e-10
            out[name][str(k)] = [observed, sum(map(len, series)) // 5, str(mean)]
    return out


def leaderboard(data, report):
    for label, table in data.items():
        ids = table["ids"]
        wins = {
            name: {s for j, s in enumerate(ids) if (int(code, 16) >> j) % 2}
            for name, code in table["resolved"].items()
        }
        names = sorted(wins, key=lambda x: (len(wins[x]), x), reverse=True)
        for k, method in [(k, m) for k in [4, 5] for m in ["hash", "repo_issue"]]:
            order = (
                sorted(ids, key=lambda x: hashlib.sha256(x.encode()).digest())
                if method == "hash"
                else ids
            )
            groups = [set(order[i : i + 5]) for i in range(0, len(ids), 5)]
            totals = [sum(len(wins[s] & g) >= k for g in groups) for s in names]
            expected = report[label][str(k)]["fixed"][method]
            assert totals == expected["scores"]
            pairs = [
                (i, j)
                for i, j in combinations(range(len(names)), 2)
                if len(wins[names[i]]) != len(wins[names[j]])
            ]
            assert sum(totals[i] < totals[j] for i, j in pairs) == expected["reversed"]
            assert sum(totals[i] == totals[j] for i, j in pairs) == expected["new_ties"]
            assert [
                s for s, v in zip(names, totals, strict=True) if v == max(totals)
            ] == expected["leaders"]
    return sum(len(t["resolved"]) for t in data.values())


def replay(cost, x, record):
    total = 0
    for arm, (label, budget) in enumerate([("calibration", 320), ("challenger", 64)]):
        rng = random.Random("/".join((record["family"], record["name"], label)))
        state = x.copy()
        value = cost(state)
        assert value == record["g"] and state == record["baseline"]
        history = []
        for t in range(1, budget + 1):
            y = state.copy()
            if record["family"] == "warehouse":
                for index in rng.sample(range(len(y)), arm + 1):
                    y[index] = 1 - y[index]
            else:
                i, j = rng.sample(range(len(y)), 2)
                if arm:
                    item = y[i]
                    del y[i]
                    y[j:j] = [item]
                else:
                    y[j], y[i] = y[i], y[j]
            if any(y):
                candidate = cost(y)
                if candidate < value:
                    state, value = y, candidate
                    history.append([t, value, y])
            if arm == 0 and t % 16 == 0:
                assert value == record["cal"][t // 16 - 1]
        if arm:
            assert value == record["challenger"]
        assert history == record["changes"][arm]
        total += budget
    return total


def raw():
    hashes = json.loads((CAL / "sources.json").read_text())

    def tokens(file):
        data = (ROOT / "grid/jobs/cal24" / file).read_bytes()
        if hashlib.sha256(data).hexdigest() != hashes[file][1]:
            raise ValueError(file)
        return data.decode().split()

    def money(token):
        x = Decimal(token) * 100000
        assert int(x) == x
        return int(x)

    proof = json.loads((CAL / "proof.json").read_text())
    prices = json.loads((CAL / "prices.json").read_text())
    rows = list(map(json.loads, (CAL / "streams.jsonl").read_text().splitlines()))
    counts = defaultdict(int)
    checked = 0
    for row in rows:
        f, name = row["family"], row["name"]
        cert = proof[f + "/" + name]
        g = row["g"]
        if f == "warehouse":
            rawdata = tokens(name + ".txt")
            m, n = map(int, rawdata[:2])
            fees = list(map(money, rawdata[3 : 2 + 2 * m : 2]))
            a = rawdata[2 + 2 * m :]
            assert len(a) == n * (m + 1)
            matrix = [
                list(map(money, a[j + 1 : j + m + 1])) for j in range(0, len(a), m + 1)
            ]
            y = prices[name]
            assert len(y) == n
            # Charge each facility for all discounts against client prices.
            savings = [
                sum(max(0, v - c) for v, c in zip(y, column, strict=True))
                for column in zip(*matrix, strict=True)
            ]
            bound = sum(y) + sum(
                min(0, fee - s) for fee, s in zip(fees, savings, strict=True)
            )

            def cost(bits, matrix=matrix, fees=fees):
                opened = [i for i, b in enumerate(bits) if b]
                return sum(fees[i] for i in opened) + sum(
                    min(row[i] for i in opened) for row in matrix
                )

            x = [0] * m
            while not all(x):
                best, idx = min(
                    (cost([int(b or j == i) for j, b in enumerate(x)]), i)
                    for i in range(m)
                    if not x[i]
                )
                if any(x) and best >= cost(x):
                    break
                x[idx] = 1
            assert bound == cert["dual"]
            ok = decision(g, g, bound)
        elif f == "qap":
            n, *v = map(int, tokens(name + ".dat"))
            a, b = [
                list(zip(*[iter(seq)] * n, strict=True))
                for seq in [v[: n * n], v[n * n :]]
            ]

            def cost(plan, a=a, b=b, n=n):
                return sum(
                    sum(
                        flow * b[u][dest] for flow, dest in zip(line, plan, strict=True)
                    )
                    for line, u in zip(a, plan, strict=True)
                )

            x = list(range(n))
            witness = cert["solution"]
            assert sorted(witness) == x
            ok = decision(g, cost(witness), 1)
        else:
            n = int(f[2:])
            i = int(name) - 1
            v = list(map(int, tokens(f + ".txt")[3 * n * i : 3 * n * (i + 1)]))
            jobs = list(zip(v[:n], v[n : 2 * n], v[2 * n :], strict=True))

            def cost(plan, jobs=jobs):
                end = sum(j[0] for j in jobs)
                total = 1
                for j in reversed(plan):
                    p, w, d = jobs[j]
                    total += max(0, end - d) * w
                    end -= p
                return total

            x = sorted(range(n), key=lambda j, jobs=jobs: jobs[j][2])
            published = int(tokens("wtopt" + str(n) + ".txt")[i]) + 1
            unknown = {40: {19}, 50: {11, 12, 14, 19, 36, 44, 66, 87, 88, 111}}
            lower = 1 if i + 1 in unknown[n] else published
            assert row["lower"] == lower
            witness = min(row["challenger"], row["cal"][-1])
            if cert.get("solution") is not None:
                assert sorted(cert["solution"]) == list(range(n))
                witness = min(witness, cost(cert["solution"]))
            ok = decision(g, witness, lower)
        assert ok == cert["feasible"]
        checked += replay(cost, x, row)
        counts[f] += ok
    return {"attainable": dict(counts), "proposals": checked, "rows": len(rows)}


def enumerate_repairs(saved):
    """Enumerate restricted common-program plans without the optimizer."""
    from itertools import product
    from math import lcm

    rows = list(map(json.loads, (CAL / "streams.jsonl").read_text().splitlines()))
    results = {}
    for k in (4, 5):
        total = 0
        uniform = Fraction(0)
        relaxed = Fraction(0)
        examined = 0
        records = saved["plans_at_320"]
        assert len(records) * 5 == len(rows)
        for j, record in enumerate(records):
            group = rows[5 * j : 5 * j + 5]
            assert record["ids"] == [r["name"] for r in group]
            got = record[str(k)]
            best = None
            shared = None
            for arm in [0, 1]:
                options = []
                for r in group:
                    gains = {}
                    for t, c, _ in r["changes"][arm]:
                        gain = Fraction(r["lower"], c) - Fraction(r["lower"], r["g"])
                        if gain >= Fraction(1, 100):
                            gains.setdefault(
                                max(Fraction(1, 20) - gain, Fraction(0)), t
                            )
                    options.append(gains)
                scale = lcm(*(cost.denominator for opt in options for cost in opt))
                for subset in combinations(range(5), k):
                    choices = [
                        [(int(cost * scale), t) for cost, t in options[i].items()]
                        for i in subset
                    ]
                    for plan in product(*choices):
                        examined += 1
                        times = sum(x[1] for x in plan)
                        if times > 320:
                            continue
                        costs = [x[0] for x in plan]
                        if shared is None or max(costs) < shared * scale:
                            shared = Fraction(max(costs), scale)
                        if best is None or sum(costs) <= best[0] * scale:
                            obj = (
                                Fraction(sum(costs), scale),
                                k - costs.count(0),
                                times,
                            )
                            best = obj if best is None else min(best, obj)
                        if not any(costs):
                            break
            if best is None:
                assert got is None
                continue
            assert best == (Fraction(got["loss"]), got["edits"], got["moves"])
            plan = got["plan"]
            assert (
                len({a for i, a, n, m in plan}) == 1
                and len(plan) == len({i for i, a, n, m in plan}) == k
            )
            assert sum(n for i, a, n, m in plan) == best[2] <= 320
            assert sum(Fraction(1, 20) - Fraction(m) for i, a, n, m in plan) == best[0]
            for i, arm, t, m in plan:
                row = group[i]
                w = next(c for step, c, _ in row["changes"][arm] if step == t)
                assert Fraction(1, 100) <= Fraction(m) <= Fraction(1, 20)
                assert Fraction(row["lower"], w) >= Fraction(
                    row["lower"], row["g"]
                ) + Fraction(m)
            total += 1
            relaxed += best[0]
            uniform += 5 * shared
        summary = saved["frontier"][f"{k}/320/lower"]
        assert (
            total == summary["common"]
            and round(100 * float(relaxed), 7) == summary["loss_points"]
        )
        results[str(k)] = {
            "sets": total,
            "per_item_loss_points": float(100 * relaxed),
            "best_uniform_loss_points": float(100 * uniform),
            "enumerated": examined,
        }
    return results


def offline():
    here = ROOT / "joint"

    def load(file):
        return json.loads((here / file).read_text())

    return {
        "groups": panels(),
        "swe_reports": leaderboard(load("resolved.json"), load("ranks.json")),
        "repairs": enumerate_repairs(load("repair.json")),
    }


if __name__ == "__main__":
    print(json.dumps({**offline(), "raw": raw()}, indent=2, sort_keys=True))
