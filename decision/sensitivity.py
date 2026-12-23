"""Explore action-order sensitivity and integrate the two-step policy exactly."""

import json
import math
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from decision.analysis import check, render, save
from decision.collect import digest, engine
from decision.design import ARMS, DATA, HERE, MODELS, prompt


def inputs():
    cases = json.loads((HERE / "cases.json").read_text())
    rows = [json.loads(x) for x in (HERE / "actions.jsonl").read_text().splitlines()]
    check(cases, rows)
    return cases, rows


def cached(rows):
    out = {}
    for row in rows:
        for turn in row["turns"]:
            key = (row["model"], turn["prompt"])
            value = {k: turn[k] for k in ("ids", "tokens", "chat", "logits")}
            assert out.setdefault(key, value) == value
    return out


def states(case, row):
    order = row["order"]
    for offset in range(4):
        yield prompt(case, row["arm"], order[offset:] + order[:offset], 0)
    for edit in (1, 2, 3):
        yield prompt(case, row["arm"], order, edit)


def collect(name):
    cases, rows = inputs()
    old = cached(rows)
    call = engine(name)
    out = DATA / "policies" / name
    out.mkdir(parents=True, exist_ok=True)
    for row in rows:
        if row["model"] != name:
            continue
        case = cases[f"{row['task']}/{row['i']}"]
        for msg, sequence in states(case, row):
            key = digest(msg)
            path = out / (key + ".json")
            if (name, key) in old or path.exists():
                continue
            evidence = call(msg, len(sequence))
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(evidence, allow_nan=False))
            tmp.replace(path)
    print(name, len(list(out.glob("*.json"))), flush=True)


def probabilities(vals):
    v = [math.exp(x - max(vals)) for x in vals]
    return [x / sum(v) for x in v]


def policy(case, row, lookup):
    moves = []
    for msg, options in states(case, row):
        record = lookup(row["model"], digest(msg))
        scores = record["logits"]
        assert len(scores) == len(options) == len(record["ids"]) and all(
            map(math.isfinite, scores)
        )
        moves.append(dict(zip(options, probabilities(scores), strict=True)))
    grades = case["grades"]
    finals = [moves[0][0], 0.0, 0.0, 0.0]
    forced = 0.0
    for edit in (1, 2, 3):
        for action, p in moves[3 + edit].items():
            w = moves[0][edit] * p
            finals[action or edit] += w
            if action:
                forced += w
    assert abs(sum(finals) - 1) < 1e-10
    start = grades[0]
    d = {
        "submit": moves[0][0],
        "rotated": mean(m[0] for m in moves[:4]),
        "forced": forced,
        "worse": sum(p for p, x in zip(finals, grades, strict=True) if x < start),
        "delta": sum(p * (x - start) for p, x in zip(finals, grades, strict=True)),
    }
    for move in moves[:4]:
        d["ABCD"[list(move).index(0)]] = move[0]
    return d


def variation(p, q):
    assert len(p) == len(q)
    n = len(p)
    pdf = [1.0]
    for proba in [*p, *(1 - x for x in q)]:
        pdf = [
            (1 - proba) * a + proba * b
            for a, b in zip([*pdf, 0.0], [0.0, *pdf], strict=True)
        ]
    assert abs(sum(pdf) - 1) < 1e-10
    cdf = 0.0
    values = []
    for i, d in enumerate(pdf):
        cdf += d
        for v in (0.025, 0.975):
            if cdf - d < v <= cdf:
                values.append((i - n) / n)
    return {
        "expectation": mean(p) - mean(q),
        "sampling_sd": math.sqrt(sum(x * (1 - x) for x in p + q)) / n,
        "central_95": values,
        "nonpositive": sum(pdf[: n + 1]),
    }


def analysis(cases, rows, extra):
    old = cached(rows)
    used = set()

    def lookup(m, k):
        if (m, k) in old:
            return old[m, k]
        used.add((m, k))
        return extra[m, k]

    samples = [(r, policy(cases[f"{r['task']}/{r['i']}"], r, lookup)) for r in rows]
    assert set(extra) == used

    def group(model=None, task=None):
        selected = {
            a: [
                x
                for r, x in samples
                if r["arm"] == a
                and (not model or r["model"] == model)
                and (not task or r["task"] == task)
            ]
            for a in ARMS
        }
        return {
            a: {k: mean(x[k] for x in g) for k in g[0]} for a, g in selected.items()
        }

    return {
        "arms": group(),
        "models": {m: group(model=m) for m in MODELS},
        "tasks": {t: group(task=t) for t in sorted({r["task"] for r in rows})},
        "sampling": variation(
            *[
                [x["submit"] for r, x in samples if r["arm"] == a]
                for a in ("pass", "valid")
            ]
        ),
        "additional_prompts": len(used),
    }


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:2] == ["collect"]:
        collect(sys.argv[2])
    else:
        cases, rows = inputs()
        if sys.argv[1:] == ["export"]:
            extra = {
                (m, path.stem): json.loads(path.read_text())
                for m in MODELS
                for path in sorted((DATA / "policies" / m).glob("*.json"))
            }
            result = analysis(cases, rows, extra)
            save(
                "additional.jsonl",
                "".join(
                    json.dumps([m, k, v], allow_nan=False, separators=(",", ":")) + "\n"
                    for (m, k), v in extra.items()
                ),
            )
            save("policy.json", render(result))
        public = {
            (m, k): v
            for m, k, v in map(
                json.loads, (HERE / "additional.jsonl").read_text().splitlines()
            )
        }
        output = render(analysis(cases, rows, public))
        assert (HERE / "policy.json").read_text() == output
        print(output, end="")
