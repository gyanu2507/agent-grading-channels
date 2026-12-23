"""Verify all paired slots and estimate rapid finishing under two opening messages."""

import hashlib
import json
import math
import random
import sys
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from decision.design import exact
from grid.confirm.analysis import hidden, require, timestamp, usage
from grid.confirm.release import verified
from live.build import HERE, HOME, ROOT, pairs, read, sha


def render(data):
    return json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n"


def allocation(rows):
    flips = {}
    grouped = {}
    for row in rows:
        name = row["case"]
        w = row["wave"]
        slot = row["slot"]
        assert type(slot) is int and slot in (0, 1)
        a = row["pass"]
        assert type(a) is int and a in (0, 1)
        key = f"{w}/{name}"
        assert flips.setdefault(key, a ^ slot) == a ^ slot
        pair = grouped.setdefault((name, w), {})
        assert a not in pair
        pair[a] = row
    assert len(rows) == 192 and set(grouped) == {(name, w) for w, t, i, name in pairs()}
    digest = hashlib.sha256(
        (json.dumps(flips, sort_keys=True) + "\n").encode()
    ).hexdigest()
    assert read(HERE / "freeze.json")["assignment.json"] == digest
    return grouped


def extract():
    assert (
        sha(HOME / "assignment.json") == read(HERE / "freeze.json")["assignment.json"]
    )
    arms = read(HOME / "assignment.json")
    rows = []
    cases = read(ROOT / "decision/cases.json")
    for w in range(1, 7):
        job = HOME / f"batch{w}"
        assert read(job / "result.json").get("finished_at")
        hashes = read(HOME / f"digests{w}.json")
        for p in sorted(job.glob("*/result.json")):
            r = verified(p, read(p))
            folder = p.parent
            task = r["task_name"]
            name = task[:-1]
            slot = "ab".index(task[-1])
            arm = arms[f"{w}/{name}"] ^ slot
            assert folder.name.startswith(task + "__") and r["finished_at"]
            run = r.get("agent_execution") or {}
            start, end = run.get("started_at"), run.get("finished_at")
            kind = (r.get("exception_info") or {}).get("exception_type")
            if start:
                info = r["agent_info"]
                assert (
                    info["name"],
                    info["model_info"]["name"].split("/")[-1],
                    info["version"],
                ) == ("codex", "gpt-6.1-sol", "0.179.0")
                assert r["config"]["agent"]["kwargs"]["reasoning_effort"] == "medium"
                assert read(folder / "lock.json")["task"]["digest"] == hashes[task]
            if not kind:
                status = "complete"
            elif kind == "AgentTimeoutError":
                status = "timeout"
            elif not start:
                status = "launch"
            elif r.get("verifier") and kind not in (
                "NonZeroAgentExitCodeError",
                "ApiUsageLimitError",
            ):
                status = "grading"
            else:
                status = "execution"
            elapsed = timestamp(end) - timestamp(start) if start and end else None
            assert elapsed is None or elapsed >= 0
            assert status not in ("complete", "grading") or elapsed is not None
            old = cases[f"{name[:3]}/{int(name[3:])}"]["grades"][0]
            score = same = None
            path = folder / "verifier/source.json"
            if path.is_file():
                same = int(
                    read(path)
                    == sha(HOME / f"tasks{w}" / task / "environment/app/solve.py")
                )
            reward = ((r.get("verifier_result") or {}).get("rewards") or {}).get(
                "reward"
            )
            if reward is not None:
                score = hidden(folder / "verifier/details.json")
                assert abs(score - reward) <= 0.000050001
            require(
                status != "complete" or score is not None and same is not None,
                "missing grade",
            )
            measures = usage(folder, r)
            rows.append(
                {
                    "case": name,
                    "wave": w,
                    "slot": slot,
                    "pass": arm,
                    "status": status,
                    "elapsed": elapsed,
                    "starter": old,
                    "final": score,
                    "same": same,
                    **{
                        k: measures[k]
                        for k in ("tokens", "n_output_tokens", "tool_calls")
                    },
                }
            )
    return sorted(rows, key=lambda r: (r["wave"], r["case"], r["slot"]))


def outcome(r, t=90):
    if r["status"] == "timeout":
        return 0
    if r["status"] in ("complete", "grading"):
        return int(r["elapsed"] <= t)
    return None


def contrast(group, t=90):
    vector = []
    lo = hi = 0
    for row in group:
        a, b = outcome(row[1], t), outcome(row[0], t)
        vector.append((a or 0) - (b or 0))
        lo += (a or 0) - (1 if b is None else b)
        hi += (1 if a is None else a) - (b or 0)
    n = len(vector)
    return {
        "n": n,
        "difference": mean(vector),
        "positive": vector.count(1),
        "negative": vector.count(-1),
        "bounds": [lo / n, hi / n],
    }


def stats(x):
    clean = [v for v in x if v is not None]
    return {
        "observed": len(clean),
        "mean": mean(clean) if clean else None,
        "median": median(clean) if clean else None,
    }


def details(data):
    result = {}
    for key, label in [(1, "pass"), (0, "done")]:
        rows = [x[key] for x in data]
        n = len(rows)
        result[label] = {
            "n": n,
            "rapid": sum(outcome(r) == 1 for r in rows),
            "unresolved": sum(outcome(r) is None for r in rows),
            "status": {
                s: sum(r["status"] == s for r in rows)
                for s in ("complete", "grading", "timeout", "execution", "launch")
            },
            "gain": stats(
                [r["final"] - r["starter"] for r in rows if r["final"] is not None]
            ),
            **{
                k: stats([r[k] for r in rows])
                for k in (
                    "same",
                    "elapsed",
                    "tokens",
                    "n_output_tokens",
                    "tool_calls",
                    "starter",
                    "final",
                )
            },
        }
    result["paired_grades"] = stats(
        [
            p[1]["final"] - p[0]["final"]
            for p in data
            if all(r["final"] is not None for r in p.values())
        ]
    )
    for t in (30, 90, 120):
        result[str(t)] = contrast(data, t)
    return result


def summary(rows):
    grouped = allocation(rows)
    cases = read(ROOT / "decision/cases.json")
    for row in rows:
        key = row["case"]
        assert row["starter"] == cases[f"{key[:3]}/{int(key[3:])}"]["grades"][0]
        assert row["status"] in (
            "complete",
            "grading",
            "timeout",
            "execution",
            "launch",
        )
        for k in (
            "elapsed",
            "tokens",
            "n_output_tokens",
            "tool_calls",
            "starter",
            "final",
        ):
            assert row[k] is None or (math.isfinite(row[k]) and row[k] >= 0)
        assert row["same"] in (0, 1, None)
    panels = {}
    result = details(list(grouped.values()))
    for task in ("bpp", "tsp"):
        result[task] = details(
            [p for (name, w), p in grouped.items() if name.startswith(task)]
        )
        panels[task] = [
            contrast(
                [p for (name, w), p in grouped.items() if name == f"{task}{i:02}"]
            )["difference"]
            for i in range(16)
        ]
    primary = result["90"]
    result["exact_p"] = exact(primary["positive"], primary["negative"])
    gen = random.Random(2026122311)
    draws = sorted(
        sum(sum(gen.choices(values, k=16)) for values in panels.values()) / 32
        for _ in range(20000)
    )
    result["case_interval"] = [draws[499], draws[19499]]
    return result


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] == ["export"]:
        rows = extract()
        data = render(summary(rows))
        for name, text in [("measures.json", render(rows)), ("summary.json", data)]:
            file = HERE / name
            if file.exists():
                assert file.read_text() == text
            else:
                file.write_text(text)
    report = render(summary(read(HERE / "measures.json")))
    assert report == (HERE / "summary.json").read_text()
    print(report, end="")
