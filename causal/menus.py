"""Enumerate message schedules from stored action scores and the original sampler."""

import hashlib
import json
import math
from collections import Counter, defaultdict
from itertools import permutations, product
from pathlib import Path
from statistics import mean

from decision.analysis import check
from decision.design import MODELS, TASKS, choose, prompt, rng

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("valid", "pass", "neutral")
SCHEDULES = tuple(product(ARMS, repeat=2))
VALUE = ("submit", "voluntary", "edits", "grade", "worse")


def read(path):
    return json.loads((ROOT / path).read_text())


def states():
    cases = read("decision/cases.json")
    rows = [
        json.loads(x)
        for x in (ROOT / "decision/actions.jsonl").read_text().splitlines()
    ]
    original = check(cases, rows)
    index = {}
    groups = defaultdict(list)
    for row in rows:
        groups[row["model"], row["task"], row["i"]].append(row)
        for turn in row["turns"]:
            key = (row["model"], turn["prompt"])
            assert index.setdefault(key, turn["logits"]) == turn["logits"]
    for line in (ROOT / "decision/additional.jsonl").read_text().splitlines():
        m, h, r = json.loads(line)
        assert (m, h) not in index
        index[m, h] = r["logits"]
    for (m, t, i), group in groups.items():
        case = cases[f"{t}/{i}"]
        order = group[0]["order"]
        table = {}
        for arm, current in product(ARMS, range(4)):
            text, options = prompt(case, arm, order, current)
            logits = index[m, hashlib.sha256(text.encode()).hexdigest()]
            assert len(logits) == len(options) and all(map(math.isfinite, logits))
            weights = [math.exp(v - max(logits)) for v in logits]
            table[arm, current] = (
                options,
                logits,
                {a: p / sum(weights) for a, p in zip(options, weights, strict=True)},
            )
        for edit in (1, 2, 3):
            if not case["passing"][edit]:
                assert all(table[a, edit] == table["valid", edit] for a in ARMS)
        draws = [
            tuple(rng(m, t, i, j, k, "policy").random() for k in (0, 1))
            for j in range(3)
        ]
        for row in group:
            arm = row["arm"]
            observed = replay(table, (arm, arm), draws[row["j"]])
            assert observed == [u["action"] for u in row["turns"]]
            assert (
                outcome(observed, case["grades"])["grade"]
                == original[m, t, i][arm]["grade"]
            )
        yield (m, t, i), group, case, table, draws


def replay(table, schedule, draws):
    current = 0
    actions = []
    for arm, u in zip(schedule, draws, strict=True):
        options, logits, _ = table[arm, current]
        current = options[choose(logits, u)]
        actions.append(current)
        if not current:
            break
    return actions


def outcome(actions, grades):
    final = actions[-1] or actions[0]
    return {
        "grade": grades[final],
        "worse": int(grades[final] < grades[0]),
        "submit": int(actions[0] == 0),
        "voluntary": int(actions[-1] == 0),
        "edits": sum(bool(k) for k in actions),
    }


def distribution(table, schedule, grades):
    start, end = schedule
    paths = []
    for a, p in table[start, 0][2].items():
        if a == 0:
            paths.append((p, outcome([a], grades)))
        else:
            for b, q in table[end, a][2].items():
                paths.append((p * q, outcome([a, b], grades)))
    assert len(paths) == 10 and abs(sum(p for p, _ in paths) - 1) < 1e-12
    scores = Counter()
    for p, r in paths:
        scores[r["grade"]] += p
    return {k: sum(p * r[k] for p, r in paths) for k in VALUE}, scores


def bounds(x, y):
    """Sharp probability bounds for strict improvement X > Y given only the marginals."""
    keys = sorted(set(x) | set(y))
    fx = fy = lo = 0
    hi = 1
    for v in keys:
        fx += x.get(v, 0)
        hi = min(hi, 1 - fx + fy)
        fy += y.get(v, 0)
        lo = max(lo, fy - fx)
    return max(0, lo), max(0, hi)


def contrast(records, a, b):
    values = defaultdict(list)
    for _, expected, sampled, observed in records:
        for name in VALUE:
            x = expected[a, a][0][name]
            y = expected[b, b][0][name]
            first = expected[a, b][0][name]
            second = expected[b, a][0][name]
            for k, z in [
                ("total", x - y),
                ("early", (first - y + x - second) / 2),
                ("late", (second - y + x - first) / 2),
                ("interaction", x + y - first - second),
            ]:
                values[name + "_" + k].append(z)
            values["observed_" + name].append(observed[a][name] - observed[b][name])
        pa, pb = (expected[k, k][0]["submit"] for k in (a, b))
        for k, v in [
            ("more", (max(0, pa - pb), min(pa, 1 - pb))),
            ("less", (max(0, pb - pa), min(pb, 1 - pa))),
            ("gain", bounds(expected[a, a][1], expected[b, b][1])),
            ("loss", bounds(expected[b, b][1], expected[a, a][1])),
        ]:
            values[k + "_lower"].append(v[0])
            values[k + "_upper"].append(v[1])
        for u, v in zip(sampled[a, a], sampled[b, b], strict=True):
            for k, z in [
                ("more", u["submit"] > v["submit"]),
                ("less", u["submit"] < v["submit"]),
                ("gain", u["grade"] > v["grade"]),
                ("loss", u["grade"] < v["grade"]),
            ]:
                values[k + "_count"].append(z)
            for name in VALUE:
                values[name + "_fixed"].append(u[name] - v[name])
    return {k: sum(v) if k.endswith("_count") else mean(v) for k, v in values.items()}


def permutation(records, a, b):
    dist = {0: 1}
    observed = 0
    for _, _, sampled, actual in records:
        observed += actual[a]["submit"] - actual[b]["submit"]
        increments = Counter(
            sampled[a, a][i]["submit"] - sampled[b, b][j]["submit"]
            for i, j in permutations(range(3), 2)
        )
        nxt = Counter()
        for i, count in dist.items():
            for d, w in increments.items():
                nxt[i + d] += count * w
        dist = nxt
    n = sum(dist.values())
    assert n == 6 ** len(records) and dist[observed] > 0

    def quantile(q):
        total = 0
        for k in sorted(dist):
            total += dist[k]
            if total * 1000 >= q * n:
                return k
        raise ValueError

    return {
        "observed": observed,
        "central_95": [quantile(25), quantile(975)],
        "mean": sum(k * c for k, c in dist.items()) / n,
        "at_least_observed": sum(v for k, v in dist.items() if k >= observed) / n,
        "nonpositive": sum(v for k, v in dist.items() if k <= 0) / n,
    }


def schedule_summary(records):
    return {
        f"{a}/{b}": {k: mean(r[1][a, b][0][k] for r in records) for k in VALUE}
        for a, b in SCHEDULES
    }


def report():
    data = []
    for key, rows, case, table, draws in states():
        grades = case["grades"]
        probs = {s: distribution(table, s, grades) for s in SCHEDULES}
        fixed = {
            s: [outcome(replay(table, s, u), grades) for u in draws] for s in SCHEDULES
        }
        observed = {r["arm"]: fixed[r["arm"], r["arm"]][r["j"]] for r in rows}
        data.append((key, probs, fixed, observed))
    assert len(data) == 384
    tags = read("external/unconstrained.json")["affected_cases"]
    omit = set(tags["visible"] + tags["hidden"])
    assert len(omit) == 9
    clean = [r for r in data if f"{r[0][1]}{r[0][2]:02d}" not in omit]
    external = [r for r in data if r[0][1] in ("tsp", "bpp")]
    groups = {
        "all": data,
        "strict": clean,
        "internal": [r for r in data if r[0][1] not in ("bpp", "tsp")],
        "external": external,
        "external_clean": [r for r in clean if r[0][1] in ("bpp", "tsp")],
        "tsp_clean": [r for r in clean if r[0][1] == "tsp"],
    }
    for k in [*MODELS, *TASKS]:
        groups[k] = [r for r in data if k in r[0][:2]]
    out = {}
    for label, records in groups.items():
        out[label] = {"n": len(records), "schedules": schedule_summary(records)}
        for b in ("valid", "neutral"):
            d = contrast(records, "pass", b)
            if label in ("all", "strict"):
                d["permutation"] = permutation(records, "pass", b)
                assert (
                    abs(d["permutation"]["mean"] / len(records) - d["submit_fixed"])
                    < 1e-10
                )
            out[label][b] = d
    base = read("decision/policy.json")["arms"]
    for a in ARMS:
        s = out["all"]["schedules"][a + "/" + a]
        assert (
            abs(s["submit"] - base[a]["submit"]) < 1e-12
            and abs(s["voluntary"] + base[a]["forced"] - 1) < 1e-12
        )
        assert abs(s["worse"] - base[a]["worse"]) < 1e-12
    train = out["internal"]["schedules"]
    choice = max(train, key=lambda s: train[s]["grade"])
    transfer = {"choice": choice}
    for g in ("internal", "external", "bpp", "tsp", "external_clean", "tsp_clean"):
        group = out[g]["schedules"]
        best = max(group, key=lambda s: group[s]["grade"])
        transfer[g] = {
            "best": best,
            "regret": group[best]["grade"] - group[choice]["grade"],
            "vs_constant": {
                a: group[choice]["grade"] - group[a + "/" + a]["grade"] for a in ARMS
            },
        }
    return {"groups": out, "transfer": transfer}
