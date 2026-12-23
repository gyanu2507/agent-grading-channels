"""Verify every decision and replay the frozen contrasts without model access."""

import hashlib
import json
import math
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from decision.design import (
    ARMS,
    DATA,
    HERE,
    MODELS,
    TASKS,
    blocks,
    choose,
    exact,
    load_bank,
    prompt,
    rng,
)


def render(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, indent=2) + "\n"


def sanitize():
    out = {}
    for (task, i), case in load_bank().items():
        programs = case.pop("programs")
        case["grades"] = [mean(p["hidden"]) for p in programs]
        case["program_ids"] = [p["id"] for p in programs]
        out[f"{task}/{i}"] = case
    return out


def check(bank, rows):
    assert set(bank) == {f"{t}/{i}" for t in TASKS for i in range(16)}
    triples = {}
    seen = {}
    iterator = iter(rows)
    for model in MODELS:
        for task, i, j, arm, codes in blocks(model):
            case = bank[f"{task}/{i}"]
            assert case["passing"][0] and all(
                math.isfinite(x) and x > 0 for x in case["grades"]
            )
            r = next(iterator)
            assert (model, task, i, j, arm, codes) == tuple(
                r[k] for k in ("model", "task", "i", "j", "arm", "order")
            )
            current = 0
            for t in range(2):
                turn = r["turns"][t]
                msg, seq = prompt(case, arm, codes, current)
                assert hashlib.sha256(msg.encode()).hexdigest() == turn["prompt"]
                assert turn["draw"] == rng(model, task, i, j, t, "policy").random()
                logits = turn["logits"]
                assert len(logits) == len(turn["ids"]) == len(seq)
                assert len(set(turn["ids"])) == len(seq) and turn["tokens"] > 0
                assert turn["ids"] == seen.setdefault(model, turn["ids"])[: len(seq)]
                a = seq[choose(logits, turn["draw"])]
                assert a == turn["action"]
                if t == 0:
                    p = [math.exp(x - max(logits)) for x in logits]
                    prob = p[seq.index(0)] / sum(p)
                if not a:
                    break
                current = a
            assert len(r["turns"]) == t + 1 and current == r["final"]
            grade = case["grades"][current]
            delta = grade - case["grades"][0]
            triples.setdefault((model, task, i), {})[arm] = {
                "submit": int(current == 0),
                "prob": prob,
                "label": "ABCD"[codes.index(0)],
                "tokens": r["turns"][0]["tokens"],
                "forced": int(a != 0),
                "delta": delta,
                "grade": grade,
                "start": case["grades"][0],
                "better": int(delta > 0),
                "worse": int(delta < 0),
                "tied": int(delta == 0),
            }
    assert next(iterator, None) is None and len(triples) == 384
    assert all(set(v) == set(ARMS) for v in triples.values())
    return triples


def effects(triples):
    groups = {}
    for arm in ARMS:
        z = [x[arm] for x in triples]
        groups[arm] = {
            k: sum(x[k] for x in z)
            for k in ("submit", "forced", "better", "worse", "tied")
        }
        groups[arm].update(
            {
                k: mean(x[k] for x in z)
                for k in ("prob", "tokens", "grade", "start", "delta")
            }
        )

    def compare(a, b):
        d = [x[a]["submit"] - x[b]["submit"] for x in triples]
        return {
            "positive": d.count(1),
            "negative": d.count(-1),
            "difference": mean(d),
            "probability_difference": groups[a]["prob"] - groups[b]["prob"],
            "grade_difference": groups[a]["grade"] - groups[b]["grade"],
        }

    return {
        "n": len(triples),
        "arms": groups,
        "pass_valid": compare("pass", "valid"),
        "pass_neutral": compare("pass", "neutral"),
        "neutral_valid": compare("neutral", "valid"),
    }


def interval(data):
    random = rng("bootstrap")
    panel = [
        [
            sum(
                data[m, t, i]["pass"]["submit"] - data[m, t, i]["valid"]["submit"]
                for m in MODELS
            )
            for i in range(16)
        ]
        for t in TASKS
    ]
    estimates = sorted(
        sum(sum(random.choices(row, k=16)) for row in panel) / len(data)
        for _ in range(20000)
    )
    return [estimates[499], estimates[19499]]


def report(data):
    overall = effects(list(data.values()))
    primary = overall["pass_valid"]
    p = exact(primary["positive"], primary["negative"])

    def sub(pred):
        return effects(
            [z for (m, t, i), z in data.items() if pred(m, t, z["pass"]["label"])]
        )

    return {
        "overall": overall,
        "exact_p": p,
        "bonferroni_p": min(1, 2 * p),
        "interval": interval(data),
        "model": {k: sub(lambda m, t, l, k=k: m == k) for k in MODELS},
        "task": {k: sub(lambda m, t, l, k=k: t == k) for k in TASKS},
        "model_task": {
            m0 + "/" + t0: sub(lambda m, t, l, m0=m0, t0=t0: m == m0 and t == t0)
            for m0 in MODELS
            for t0 in TASKS
        },
        "label": {k: sub(lambda m, t, l, k=k: l == k) for k in "ABCD"},
        "omit_model": {k: sub(lambda m, t, l, k=k: m != k) for k in MODELS},
        "omit_task": {k: sub(lambda m, t, l, k=k: t != k) for k in TASKS},
        "external": sub(lambda m, t, l: t in ("tsp", "bpp")),
    }


def save(name, text):
    path = HERE / name
    if path.exists():
        assert path.read_text() == text
    else:
        path.write_text(text)


def export():
    bank = sanitize()
    rows = []
    for model in MODELS:
        files = sorted((DATA / "decisions" / model).glob("*.json"))
        assert len(files) == 288
        rows.extend(json.loads(f.read_text()) for f in files)
    results = report(check(bank, rows))
    save("cases.json", render(bank))
    save(
        "actions.jsonl",
        "".join(
            json.dumps(r, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n"
            for r in rows
        ),
    )
    save("summary.json", render(results))


def replay():
    bank = json.loads((HERE / "cases.json").read_text())
    rows = [json.loads(s) for s in (HERE / "actions.jsonl").read_text().splitlines()]
    return render(report(check(bank, rows)))


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] == ["export"]:
        export()
    out = replay()
    assert out == (HERE / "summary.json").read_text()
    print(out, end="")
