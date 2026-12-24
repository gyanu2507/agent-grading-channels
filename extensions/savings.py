"""Resource accounting for an intervention that could never be assigned."""

import csv
import json
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

from paper.feasibility import check
from thresholds import check as classify

ROOT = Path(__file__).resolve().parents[1]


def slots():
    with (ROOT / "grid/replication/measures.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["task"] == "fit"]
    assert len(rows) == 24 and all(not r["offer"] for r in rows)
    return rows


def extract():
    archive = {}
    for agent in ("sol", "composer"):
        trials = sorted(
            (
                json.loads(f.read_bytes())
                for f in (ROOT / "grid/jobs" / f"signal-{agent}").glob(
                    "fit-signal__*/result.json"
                )
            ),
            key=lambda x: x["started_at"],
        )
        assert len(trials) == 12
        for i, t in enumerate(trials, 1):
            a = t["agent_result"] or {}
            e = t["agent_execution"]
            duration = (
                datetime.fromisoformat(e["finished_at"])
                - datetime.fromisoformat(e["started_at"])
            ).total_seconds()
            archive[agent, i] = (
                duration,
                a.get("n_input_tokens"),
                a.get("n_output_tokens"),
            )
    out = []
    for r in slots():
        d, x, y = archive.pop((r["agent"], int(r["attempt"])))
        assert abs(d - float(r["duration"])) < 0.001
        out.append([r["agent"], int(r["attempt"]), x or None, y or None])
    assert not archive
    return out


def profile():
    with tempfile.TemporaryDirectory() as d:
        binary = Path(d) / "solve"
        start = time.perf_counter()
        subprocess.run(
            [
                "c++",
                "-std=c++17",
                "-O3",
                str(ROOT / "paper/feasibility/search.cpp"),
                "-o",
                binary,
            ],
            check=True,
        )
        build = time.perf_counter() - start
        times = []
        for _ in range(3):
            start = time.perf_counter()
            instance = check.generate(3)
            g = check.score(instance, instance["initial"])
            m, n, _ = check.run(binary, instance)
            assert (g, m, n) == (318, 308, 16**8)
            assert classify(g, m, lower=m)["status"] == "blocked"
            times.append(time.perf_counter() - start)
        start = time.perf_counter()
        for _ in range(1000):
            assert classify(g, m, lower=m)["status"] == "blocked"
        arithmetic = (time.perf_counter() - start) / 1000
    return {
        "compile_s": build,
        "proof_s": times,
        "arithmetic_s": arithmetic,
        "usage": extract(),
    }


def report():
    measurements = json.loads(Path(__file__).with_name("profile.json").read_text())
    rows = slots()
    time_s = statistics.median(measurements["proof_s"]) + measurements["compile_s"]
    out = {}
    usage = {(a, i): (x, y) for a, i, x, y in measurements["usage"]}
    assert len(usage) == 24
    for agent in ("sol", "composer", "both"):
        selected = [r for r in rows if agent == "both" or r["agent"] == agent]
        counts = [usage[r["agent"], int(r["attempt"])] for r in selected]
        out[agent] = {
            "slots": len(selected),
            "graded": sum(bool(r["score"]) for r in selected),
            "seconds": round(sum(float(r["duration"]) for r in selected), 3),
            "with_checks": sum(int(r["checks"]) > 0 for r in selected),
            "known": sum(bool(x and y) for x, y in counts),
            "inputs": sum(x or 0 for x, y in counts),
            "outputs": sum(y or 0 for x, y in counts),
        }
    out["one_off_s"] = round(time_s, 3)
    out["net_serial_s"] = round(out["both"]["seconds"] - time_s, 3)
    ordered = json.loads(Path(__file__).with_name("ordered.json").read_text())
    checks = ordered["ordered_checks"]
    assert [r[0] for r in checks] == [1, 2, 3]
    assert all(limit == 19 * g // 20 for _, g, limit, _, _ in checks)
    assert all(v <= limit for _, _, limit, v, _ in checks[:-1])
    assert checks[-1][2:] == [302, 308, 16**8]
    ordered_time = ordered["compile_s"] + statistics.median(ordered["search_s"])
    out["ordered_s"] = round(ordered_time, 3)
    out["ordered_net_serial_s"] = round(out["both"]["seconds"] - ordered_time, 3)
    out["retained_trial_savings_s"] = 0
    return out


if __name__ == "__main__":
    print(
        json.dumps(
            profile() if "--profile" in sys.argv else report(), indent=2, sort_keys=True
        )
    )
