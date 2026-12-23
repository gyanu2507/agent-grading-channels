"""Verify delivery and assess sensitivity to the stopping window in the finished study."""

import math
import random
import sys
from collections import Counter
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from live.analysis import HERE, HOME, allocation, read, render, sha
from live.build import prompt


def audit(rows):
    mapping = {(r["wave"], r["case"], r["slot"]): r for r in rows}
    total = Counter()
    for p in HOME.glob("batch?/*/result.json"):
        w = int(p.parent.parent.name[-1])
        trial = read(p)
        name = trial["task_name"]
        row = mapping.pop((w, name[:-1], "ab".index(name[-1])))
        delivery = [
            s["message"]
            for s in read(p.parent / "agent/trajectory.json")["steps"]
            if s["source"] == "user"
        ]
        assert sum(prompt(name[:3], row["pass"]).strip() in s for s in delivery) == 1
        assert not any(prompt(name[:3], 1 - row["pass"]).strip() in s for s in delivery)
        total["prompt_verified"] += 1
        src = read(p.parent / "verifier/source.json")
        assert src and len(src) == 64
        total["file_digests"] += 1
        assert (
            int(src == sha(HOME / f"tasks{w}" / name / "environment/app/solve.py"))
            == row["same"]
        )
        h = read(p.parent / "verifier/details.json")["instances"]
        assert len(h) == 10
        scores = []
        for x in h:
            assert x["valid"] and type(x["objective"]) is int
            m = read(HOME / f"tasks{w}" / name / f"tests/reference/{x['id']}.json")[
                "objective"
            ]
            assert m <= x["objective"]
            scores.append(m / x["objective"])
        assert mean(scores) == row["final"]
        total["hidden_costs"] += len(h)
    assert not mapping
    return dict(total)


def sweep(pairs):
    events = []
    for j, pair in enumerate(pairs):
        events.extend((pair[a]["elapsed"], j, a) for a in (1, 0))
    events.sort()
    positive = negative = 0
    profile = []
    for i, (sec, j, a) in enumerate(events):
        if a:
            positive |= 1 << j
        else:
            negative |= 1 << j
        if i + 1 < len(events) and sec == events[i + 1][0]:
            continue
        changed = positive ^ negative
        if changed:
            profile.append((sec, changed, positive & changed, changed.bit_count()))
    return profile


def maximum(profile, flips):
    return max(
        (
            abs(2 * ((flips ^ positive) & changed).bit_count() - n)
            for sec, changed, positive, n in profile
        ),
        default=0,
    )


def randomization(pairs, reps=100000):
    profile = sweep(pairs)
    obs = maximum(profile, 0)
    rng = random.Random(202612230817)
    count = sum(
        maximum(profile, rng.getrandbits(len(pairs))) >= obs for _ in range(reps)
    )
    p = (1 + count) / (reps + 1)
    return {
        "max_gap": obs / len(pairs),
        "permutations": reps,
        "extreme": count,
        "monte_carlo_p": p,
        "monte_carlo_se": math.sqrt(p * (1 - p) / reps),
    }


def interval(pairs, metric):
    by_case = {}
    values = []
    for pair in pairs:
        x = pair[1][metric] - pair[0][metric]
        values.append(x)
        by_case.setdefault(pair[1]["case"], []).append(x)
    assert len(by_case) == 32 and all(len(g) == 3 for g in by_case.values())
    panel = [[mean(by_case[f"{t}{i:02}"]) for i in range(16)] for t in ("bpp", "tsp")]
    rng = random.Random(202612230818)
    sample = sorted(
        sum(sum(rng.choices(g, k=16)) for g in panel) / 32 for _ in range(20000)
    )
    return {
        "mean": mean(values),
        "median": median(values),
        "descriptive_95": [sample[499], sample[19499]],
    }


def report(rows):
    groups = allocation(rows)
    assert all(x["status"] == "complete" for x in rows)
    ordered = [groups[k] for k in sorted(groups)]
    result = {
        "all_cutoffs": randomization(ordered),
        "paired": {
            k: interval(ordered, k)
            for k in ("elapsed", "final", "n_output_tokens", "tool_calls")
        },
    }
    for t in ("bpp", "tsp"):
        sample = [r for r in rows if r["case"].startswith(t)]
        result[t] = {
            "improved": sum(r["final"] > r["starter"] for r in sample),
            "worsened": sum(r["final"] < r["starter"] for r in sample),
            "unchanged": sum(r["same"] for r in sample),
            "min_seconds": min(r["elapsed"] for r in sample),
            "max_seconds": max(r["elapsed"] for r in sample),
            "by_cutoff": {
                str(c): [
                    sum(r["pass"] == a and r["elapsed"] <= c for r in sample)
                    for a in (1, 0)
                ]
                for c in (30, 90, 120)
            },
        }
    return result


if __name__ == "__main__":
    assert __debug__
    rows = read(HERE / "measures.json")
    if sys.argv[1:] == ["audit"]:
        print(render(audit(rows)), end="")
    else:
        print(render(report(rows)), end="")
