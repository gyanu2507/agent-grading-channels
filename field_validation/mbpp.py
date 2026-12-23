"""Replay the original and edited MBPP tests against their published references."""

import argparse
import ast
import hashlib
import json
import subprocess
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVISION = "f46ca8374b4cddef97ca4208ad986049d74d296a"
BASE = (
    f"https://raw.githubusercontent.com/google-research/google-research/{REVISION}/mbpp"
)
IMAGE = "python@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14"
FILES = {
    "mbpp.jsonl": "ccf64ceae9c5403bf50a044cb6d505bfd2a2963ee58338ba268fd65beab92a9f",
    "sanitized-mbpp.json": "ca95deaa9a01ef0a6f439f88bcf0dd3db3563d22f22aad6cae04ebb9a8d8c8e9",
}
SEEDS = (0, 1)


def source(folder, name):
    file = folder / name
    if not file.exists():
        with urllib.request.urlopen(BASE + "/" + name, timeout=60) as resp:
            content = resp.read()
    else:
        content = file.read_bytes()
    if hashlib.sha256(content).hexdigest() != FILES[name]:
        raise ValueError(f"{name} does not match the pinned release")
    if not file.exists():
        file.write_bytes(content)
    return content


def load(folder):
    raw = [json.loads(s) for s in source(folder, "mbpp.jsonl").splitlines()]
    sanitized = json.loads(source(folder, "sanitized-mbpp.json"))
    result = {}
    for name, items in [("original", raw), ("edited", sanitized)]:
        for row in items:
            k = row["task_id"]
            if not 11 <= k <= 510:
                continue
            key = (name, k)
            assert key not in result
            result[key] = {
                "release": name,
                "task": k,
                "solution": row["code"],
                "setup": row.get(
                    "test_setup_code", "\n".join(row.get("test_imports", []))
                ),
                "tests": row["test_list"],
            }
    assert Counter(n for n, _ in result) == {"original": 500, "edited": 257}
    return result


def collect(folder, data, follow_up=False):
    output = folder / ("retry.jsonl" if follow_up else "run.jsonl")
    if output.exists():
        raise ValueError("Use an empty output folder to start another run")
    cmd = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--read-only",
        "--user",
        "65534:65534",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "32",
        "--memory",
        "192m",
        "--cpus",
        "0.8",
        "-i",
        IMAGE,
        "python",
        "-S",
        "-B",
        "-c",
        (HERE / "worker.py").read_text(),
    ]
    if follow_up:
        cmd.append("30")
    payload = "".join(
        json.dumps(dict(source_row, seed=seed)) + "\n"
        for source_row in data.values()
        for seed in SEEDS
    )
    with output.open("xb") as stream:
        subprocess.run(cmd, input=payload.encode(), stdout=stream, check=True)


def literal_case(text):
    """Conservative screen for one direct equality assertion on a named call."""
    try:
        tree = ast.parse(text)
        if len(tree.body) != 1 or not isinstance(tree.body[0], ast.Assert):
            return None
        test = tree.body[0].test
        if not (
            isinstance(test, ast.Compare)
            and len(test.ops) == 1
            and isinstance(test.ops[0], ast.Eq)
        ):
            return None
        call = test.left
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
            return None
        for arg in call.args:
            ast.literal_eval(arg)
        for kw in call.keywords:
            if kw.arg is None:
                return None
            ast.literal_eval(kw.value)
        return ast.dump(call), ast.literal_eval(test.comparators[0])
    except (SyntaxError, ValueError, TypeError):
        return None


def conflicts(cases):
    covered = 0
    calls = defaultdict(list)
    for test in cases:
        pair = literal_case(test)
        if pair is not None:
            call, output = pair
            covered += 1
            calls[call].append(output)
    repeats = [row for row in calls.values() if len(row) > 1]
    return (
        covered,
        len(repeats),
        sum(any(o != outputs[0] for o in outputs[1:]) for outputs in repeats),
    )


def summarize(folder, data, recheck=False):
    with (folder / "run.jsonl").open() as f:
        version = json.loads(next(f))
        rows = [json.loads(line) for line in f]
    runs = {(r["release"], r["task"], r["seed"]): r for r in rows}
    assert len(runs) == len(rows) == len(data) * 2
    assert runs.keys() == {(*k, seed) for k in data for seed in SEEDS}
    results = {"environment": version, "jobs": len(rows)}
    for name in ["original", "edited"]:
        checks = Counter()
        batch = Counter()
        isolated = Counter()
        for (release, task), item in data.items():
            if release != name:
                continue
            checks["tasks"] += 1
            checks["tests"] += len(item["tests"])
            literal, repeated, conflict = conflicts(item["tests"])
            checks["direct_literal_equalities"] += literal
            checks["repeated_calls"] += repeated
            checks["contradictions"] += conflict
            history = [runs[name, task, seed] for seed in SEEDS]
            status = [r["batch"] for r in history]
            batch.update(status)
            checks["batch_pass_both"] += int(status == ["pass", "pass"])
            checks["batch_change"] += int(status[0] != status[1])
            checks["individual_status_change"] += int(
                history[0]["single"] != history[1]["single"]
            )
            checks["isolated_pass_both"] += int(
                all(set(r["single"]) == {"pass"} for r in history)
            )
            for r in history:
                assert len(r["single"]) == len(item["tests"])
                isolated.update(r["single"])
                checks["joint_individual_disagree"] += int(
                    (r["batch"] == "pass") != (set(r["single"]) == {"pass"})
                )
        results[name] = {
            "summary": dict(checks),
            "batch": dict(batch),
            "isolated": dict(isolated),
        }
    paired = Counter()
    for name, task in data:
        if name != "edited":
            continue
        paired["tasks"] += 1
        statuses = [
            all(runs[release, task, s]["batch"] == "pass" for s in SEEDS)
            for release in ("original", "edited")
        ]
        paired["pass_both"] += int(all(statuses))
        paired["only_original"] += int(statuses == [True, False])
        paired["only_edited"] += int(statuses == [False, True])
        paired["neither"] += int(not any(statuses))
        if not all(statuses):
            for field in ["solution", "setup", "tests"]:
                paired[field + "_changed_on_discordant_or_failed"] += int(
                    data["original", task][field] != data["edited", task][field]
                )
    results["paired"] = dict(paired)
    failed = {
        (r["release"], r["task"])
        for r in rows
        if r["batch"] != "pass" or set(r["single"]) != {"pass"}
    }
    if failed and recheck:
        collect(folder, {k: data[k] for k in sorted(failed)}, follow_up=True)
    if failed and (folder / "retry.jsonl").exists():
        retry = [
            json.loads(x) for x in (folder / "retry.jsonl").read_text().splitlines()
        ]
        assert retry[0] == version
        retried = {(r["release"], r["task"], r["seed"]): r for r in retry[1:]}
        assert (
            set(retried) == {(*k, seed) for k in failed for seed in SEEDS}
            and len(retried) == len(retry) - 1
        )
        results["sensitivity"] = {
            "rechecked_tasks": len(failed),
            "timeout_seconds": 30,
            "batch": dict(Counter(r["batch"] for r in retried.values())),
            "isolated": dict(
                Counter(case for r in retried.values() for case in r["single"])
            ),
        }
    return results


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--collect",
        action="store_true",
        help="Run pinned code inside an isolated Docker container",
    )
    parser.add_argument(
        "--recheck",
        action="store_true",
        help="Re-evaluate all nonpasses at 30 seconds, preserving first-run outcomes",
    )
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    samples = load(args.folder)
    if args.collect:
        collect(args.folder, samples)
    print(
        json.dumps(
            summarize(args.folder, samples, args.recheck), indent=2, sort_keys=True
        )
    )
