"""Pool masked progress, then export and analyze the complete Sol cohort."""

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from math import isfinite
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
HOME = HERE.parent / "jobs/confirm"
sys.path.insert(0, str(HERE.parents[1]))
from grid.replication import analyze, controller

TASKS = sorted(analyze.TASKS - {"fit"})
WAVES = range(1, 9)
PER_TASK = 4
SLOTS = {
    (w, t, (w - 1) * PER_TASK + i)
    for w in WAVES
    for t in TASKS
    for i in range(1, PER_TASK + 1)
}
TOKENS = ("n_input_tokens", "n_cache_tokens", "n_output_tokens")
FLOATS = ("duration", "elapsed", "score", "initial", "cost_usd")
TEXT = ("task", "agent", "status")
FIELDS = (
    "agent",
    "task",
    "wave",
    "attempt",
    "status",
    "duration",
    "checks",
    "receipts",
    "before",
    "late",
    "offer",
    "received",
    "off_clock",
    "elapsed",
    "timeout",
    "score",
    "snapshot",
    "changed",
    "initial",
    *TOKENS,
    "tokens",
    "cost_usd",
    "tool_calls",
)
LIMIT = re.compile(r"usage.?limit|quota|rate.?limit|credits? exhausted", re.IGNORECASE)


def require(test, reason):
    if not test:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def timestamp(text):
    value = datetime.fromisoformat(text)
    require(value.tzinfo is not None, "Clock without time zone")
    return value.timestamp()


def ledger(path, partial=False):
    by_trial = defaultdict(list)
    if not path.exists() and partial:
        return by_trial
    for line in path.read_bytes().splitlines(keepends=True):
        if partial and not line.endswith(b"\n"):
            continue
        e = json.loads(line)
        require(re.fullmatch(r"[a-z]+-signal__[\w-]+", e["trial"]), "Bad trial name")
        require(re.fullmatch(r"[a-f0-9]{24}", e["token"]), "Bad token")
        by_trial[e["trial"]].append(e)
    return by_trial


def progress(base):
    count = Counter(
        scheduled=len(SLOTS),
        finished=0,
        assigned=0,
        checks=0,
        receipts=0,
        errors=0,
        quota=0,
        timeouts=0,
        comparisons=0,
    )
    for wave in WAVES:
        job = base / f"wave{wave:02}"
        entries = ledger(job.with_suffix(".jsonl"), True)
        for trial, events in entries.items():
            count["assigned"] += int(any(e["arm"] is not None for e in events))
            count["checks"] += len(events)
            count["receipts"] += sum(
                (job / trial / "agent" / ("received-" + e["token"])).is_file()
                for e in events
            )
            count["comparisons"] += int(
                (job / trial / "verifier/comparison.json").is_file()
            )
        for path in job.glob("*/result.json"):
            try:
                r = read(path)
            except (FileNotFoundError, json.JSONDecodeError):
                continue
            if not r.get("finished_at"):
                continue
            count["finished"] += 1
            error = r.get("exception_info")
            if error:
                if error["exception_type"] == "AgentTimeoutError":
                    count["timeouts"] += 1
                else:
                    count["errors"] += 1
                    count["quota"] += int(
                        bool(LIMIT.search(json.dumps(error))) or quota_log(path.parent)
                    )
    return dict(count)


def hidden(path):
    details = read(path)
    items = details["instances"]
    require(
        len(items) == 10 and not details.get("resumed"),
        "Incomplete or reused hidden evaluation",
    )
    require(
        {i["id"] for i in items} == {f"h{j}" for j in range(1, 11)},
        "Wrong hidden input IDs",
    )
    for i in items:
        x = i["raw_ratio"]
        require(
            type(x) in (int, float) and isfinite(x) and x >= 0, "Invalid hidden score"
        )
        require(bool(i["valid"]) == (x > 0), "Hidden validity disagrees with raw ratio")
    return float(mean(i["raw_ratio"] for i in items))


def assignment(task, folder, events):
    first = None
    seen = set()
    receipts = []
    last = None
    bounds = controller.targets(task)
    for e in events:
        tok = e["token"]
        require(
            tok not in seen and e["trial"] == folder.name,
            "Duplicate or foreign request",
        )
        seen.add(tok)
        when = e["when"]
        require(
            isfinite(when) and (last is None or when >= last), "Invalid ledger clock"
        )
        last = when
        request = folder / "agent" / ("request-" + tok)
        if request.exists():
            require(
                read(request) == e["objectives"], "Request file differs from ledger"
            )
        passed = controller.qualifies(e["objectives"], bounds)
        require(passed is e["passed"], "Qualification mismatch")
        if passed and first is None:
            first = e
            require(
                type(e["arm"]) is int and e["arm"] in (0, 1),
                "Qualification without assignment",
            )
        arm = first["arm"] if first else None
        require(
            e["arm"] == arm and e["reply"] == int(passed and arm == 1),
            "Ledger arm or reply mismatch",
        )
        response = folder / "agent" / ("response-" + tok)
        received = (folder / "agent" / ("received-" + tok)).is_file()
        if response.exists():
            require(
                response.read_text().strip() == str(e["reply"]),
                "Incorrect response file",
            )
        elif received:
            raise ValueError("Receipt without corresponding response")
        receipts.append(int(received))
    for path in (folder / "agent").glob("received-*"):
        require(path.name.removeprefix("received-") in seen, "Unlinked receipt")
    return first, sum(receipts), receipts[events.index(first)] if first else None


def comparison(folder, first, score):
    path = folder / "verifier/comparison.json"
    if not first:
        require(not path.exists(), "Snapshot comparison without assignment")
        return None, None, None
    available = first["snapshot"]
    require(type(available) is bool, "Invalid capture flag")
    if not path.is_file():
        require(score is None, "Snapshot comparison pending")
        return int(available), None, None
    meta = read(path)
    require(
        meta["token"] == first["token"],
        "Comparison does not reference first qualifying request",
    )
    require(type(meta["missing"]) is bool, "Invalid missing flag")
    if meta["missing"]:
        return int(available), None, None
    require(available and type(meta["changed"]) is bool, "Invalid comparison")
    if meta["changed"]:
        return 1, 1, hidden(folder / "verifier/checkpoint/details.json")
    return 1, 0, score


def usage(folder, r):
    data = r.get("agent_result") or {}
    metrics = {field: data.get(field) for field in (*TOKENS, "cost_usd")}
    if metrics["cost_usd"] is not None:
        metrics["cost_usd"] = float(metrics["cost_usd"])
    path = folder / "agent/trajectory.json"
    calls = None
    if path.is_file():
        try:
            trace = read(path)
        except json.JSONDecodeError:
            trace = {}
        if trace.get("steps") and trace.get("final_metrics"):
            calls = sum(
                len(s.get("tool_calls") or [])
                for s in trace["steps"]
                if s.get("source") == "agent"
            )
    inputs, outputs = metrics["n_input_tokens"], metrics["n_output_tokens"]
    metrics["tokens"] = inputs + outputs if None not in (inputs, outputs) else None
    metrics["tool_calls"] = calls
    return metrics


def quota_log(folder):
    path = folder / "agent/codex.txt"
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 16384))
        return bool(LIMIT.search(stream.read().decode("utf-8", "replace")))


def trial(folder, r, events, digests, wave, attempt):
    name = r["task_name"]
    task = name.removesuffix("-signal")
    require(
        name in digests
        and r["trial_name"] == folder.name
        and folder.name.startswith(name + "__"),
        "Wrong trial identity",
    )
    require(
        r["finished_at"] and timestamp(r["finished_at"]) >= timestamp(r["started_at"]),
        "Unfinished trial",
    )
    error = r.get("exception_info") or {}
    kind = error.get("exception_type")
    execution = r.get("agent_execution") or {}
    start = timestamp(execution["started_at"]) if execution.get("started_at") else None
    end = timestamp(execution["finished_at"]) if execution.get("finished_at") else None
    timed = kind == "AgentTimeoutError"
    if not kind:
        status = "complete"
    elif timed:
        status = "timeout"
    elif start is None:
        status = "launch"
    elif r.get("verifier") and kind not in (
        "NonZeroAgentExitCodeError",
        "ApiUsageLimitError",
    ):
        status = "grading"
    elif LIMIT.search(json.dumps(error)) or quota_log(folder):
        status = "quota"
    else:
        status = "execution"
    if status != "launch":
        require(start is not None, "Execution clock missing")
        info = r["agent_info"]
        model = info["model_info"]["name"].split("/")[-1]
        require(
            (info["name"], model, info["version"])
            == ("codex", "gpt-6.1-sol", "0.179.0"),
            "System changed",
        )
        require(
            r["config"]["agent"]["kwargs"]["reasoning_effort"] == "medium",
            "Reasoning effort changed",
        )
    lock = folder / "lock.json"
    if lock.exists() or status != "launch":
        require(read(lock)["task"]["digest"] == digests[name], "Wrong task digest")
    first, receipts, received = assignment(task, folder, events)
    require(start is not None or not events, "Requests without execution")
    require(start is not None or end is None, "Execution end without start")
    if status in ("complete", "grading"):
        require(end is not None, "No end time for completed execution")
    duration = end - start if end is not None else None
    before = sum(e["when"] < start for e in events)
    late = sum(e["when"] > end for e in events) if end is not None else 0
    elapsed = off = arm = None
    if first:
        arm = first["arm"]
        off = int(end is None or not start <= first["when"] <= end)
        if end is not None:
            elapsed = max(0, end - first["when"])
    score = None
    reward = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    if status not in ("quota", "launch") and reward is not None:
        score = hidden(folder / "verifier/details.json")
        require(abs(score - reward) <= 0.000050001, "Reward does not match final score")
    require(score is not None or status != "complete", "Final grade missing")
    snapshot, changed, initial = comparison(folder, first, score)
    return {
        "agent": "sol",
        "task": task,
        "wave": wave,
        "attempt": attempt,
        "status": status,
        "duration": duration,
        "checks": len(events),
        "receipts": receipts,
        "before": before,
        "late": late,
        "offer": arm,
        "received": received,
        "off_clock": off,
        "elapsed": elapsed,
        "timeout": int(timed),
        "score": score,
        "snapshot": snapshot,
        "changed": changed,
        "initial": initial,
        **usage(folder, r),
    }


def extract(base):
    digests = read(base / "digests.json")
    for extra in base.glob("wave*.jsonl"):
        require(extra.stem in {f"wave{w:02}" for w in WAVES}, "Unexpected wave ledger")
    require(set(digests) == {t + "-signal" for t in TASKS}, "Wrong task roster")
    rows = []
    for w in WAVES:
        job = base / f"wave{w:02}"
        events = ledger(job.with_suffix(".jsonl"))
        records = [(p.parent, read(p)) for p in job.glob("*/result.json")]
        require(
            Counter(r["task_name"] for _, r in records)
            == Counter(dict.fromkeys(digests, PER_TASK)),
            "Incomplete or duplicate wave",
        )
        index = Counter()
        for folder, r in sorted(
            records, key=lambda pair: (timestamp(pair[1]["started_at"]), pair[0].name)
        ):
            index[r["task_name"]] += 1
            i = (w - 1) * PER_TASK + index[r["task_name"]]
            rows.append(trial(folder, r, events.pop(folder.name, []), digests, w, i))
        require(not events, "Unlinked ledger entries")
    return rows


def validate(rows):
    require(
        len(rows) == len(SLOTS)
        and {(r["wave"], r["task"], r["attempt"]) for r in rows} == SLOTS,
        "Expected all 224 scheduled slots",
    )
    for r in rows:
        require(
            set(r) == set(FIELDS) and r["agent"] == "sol", "Unexpected fields or agent"
        )
        require(
            r["status"]
            in ("complete", "grading", "timeout", "quota", "execution", "launch"),
            "Invalid status",
        )
        for field in set(r) - set(TEXT):
            x = r[field]
            if x is not None:
                require(
                    type(x) in (int, float) and isfinite(x) and x >= 0,
                    "Invalid numeric field",
                )
                require(field in FLOATS or type(x) is int, "Invalid count")
        require(r["timeout"] == int(r["status"] == "timeout"), "Timeout flag mismatch")
        require(
            r["score"] is not None or r["status"] != "complete", "Missing final grade"
        )
        require(
            r["duration"] is not None or r["status"] not in ("complete", "grading"),
            "Missing elapsed clock",
        )
        require(
            r["before"] + r["late"] <= r["checks"] and r["receipts"] <= r["checks"],
            "Invalid request counts",
        )
        total = (
            None
            if None in (r["n_input_tokens"], r["n_output_tokens"])
            else r["n_input_tokens"] + r["n_output_tokens"]
        )
        require(r["tokens"] == total, "Inconsistent token total")
        if r["offer"] is None:
            require(
                all(
                    r[k] is None
                    for k in (
                        "received",
                        "off_clock",
                        "elapsed",
                        "snapshot",
                        "changed",
                        "initial",
                    )
                ),
                "Unassigned row has assignment fields",
            )
            continue
        require(
            r["checks"] > 0
            and r["status"] != "launch"
            and all(
                r[k] in (0, 1) for k in ("offer", "received", "off_clock", "snapshot")
            ),
            "Incomplete assignment",
        )
        require(
            r["received"] <= r["receipts"]
            and r["receipts"] - r["received"] < r["checks"],
            "Invalid first receipt",
        )
        if not r["off_clock"]:
            require(
                None not in (r["elapsed"], r["duration"])
                and r["elapsed"] <= r["duration"],
                "Invalid assignment time",
            )
        require(r["changed"] in (None, 0, 1), "Invalid source comparison")
        if r["changed"] is None:
            require(r["initial"] is None, "Initial score without comparison")
        else:
            require(
                r["snapshot"]
                and (
                    r["initial"] is not None
                    if r["changed"]
                    else r["initial"] == r["score"]
                ),
                "Invalid checkpoint score",
            )


def measure(values):
    observed = [v for v in values if v is not None]
    return {
        "observed": len(observed),
        "total": sum(observed) if observed else None,
        "mean": mean(observed) if observed else None,
    }


def endpoints(row, cutoff):
    if row["timeout"]:
        return 0
    t = row["elapsed"]
    if row["off_clock"] or t is None:
        return None
    if t > cutoff:
        return 0
    return 1 if row["status"] in ("complete", "grading") else None


def describe(rows):
    pairs = [
        r["score"] - r["initial"]
        for r in rows
        if None not in (r["initial"], r["score"])
    ]
    return {
        "n": len(rows),
        "status": dict(Counter(r["status"] for r in rows)),
        "checks": sum(r["checks"] for r in rows),
        "receipts": sum(r["receipts"] for r in rows),
        "early_checks": sum(r["before"] for r in rows),
        "late_checks": sum(r["late"] for r in rows),
        "assigned": sum(r["offer"] is not None for r in rows),
        "off_clock_assigned": sum(r["off_clock"] == 1 for r in rows),
        "first_receipts": sum(r["received"] == 1 for r in rows),
        "snapshots": sum(r["snapshot"] == 1 for r in rows),
        "missing_comparisons": sum(
            r["offer"] is not None and r["changed"] is None for r in rows
        ),
        "changed": sum(r["changed"] == 1 for r in rows),
        "unchanged": sum(r["changed"] == 0 for r in rows),
        "final_minus_initial": measure(pairs),
        "increased": sum(d > 0 for d in pairs),
        "decreased": sum(d < 0 for d in pairs),
        "within_seconds": {
            str(t): dict(
                Counter(
                    "unknown" if v is None else "yes" if v else "no"
                    for v in (endpoints(r, t) for r in rows if r["offer"] is not None)
                )
            )
            for t in (30, 90, 120)
        },
        **{
            key: measure(r[key] for r in rows)
            for key in (*FLOATS, *TOKENS, "tokens", "tool_calls")
        },
    }


def primary(rows):
    if not rows:
        return None
    known = [endpoints(r, 90) for r in rows]
    prepared = [
        dict(
            r,
            rapid=int(y == 1),
            score=r["score"] if r["score"] is not None else float("nan"),
        )
        for r, y in zip(rows, known, strict=True)
    ]
    result = analyze.summarize(prepared)
    for name, arm in [("banner", 1), ("control", 0)]:
        group = [r for r in prepared if r["offer"] == arm]
        grades = measure(r["score"] for r in group if isfinite(r["score"]))
        result[name].update(graded=grades["observed"], mean_score=grades["mean"])
        result[name]["unresolved"] = sum(endpoints(r, 90) is None for r in group)
    result["unknown"] = known.count(None)
    if result["unknown"]:
        a, b = result["banner"], result["control"]
        if a["n"] and b["n"]:
            result["difference_bounds"] = [
                a["rapid"] / a["n"] - (b["rapid"] + b["unresolved"]) / b["n"],
                (a["rapid"] + a["unresolved"]) / a["n"] - b["rapid"] / b["n"],
            ]
        result["warning"] = (
            "Unresolved endpoints counted as no observed rapid finish. Inspect bounds before interpretation."
        )
    return result


def summary(rows):
    validate(rows)
    eligible = [r for r in rows if r["offer"] is not None]
    return {
        "all": describe(rows),
        "primary": primary(eligible),
        "by_arm": {
            name: describe([r for r in rows if r["offer"] == arm])
            for name, arm in [("banner", 1), ("control", 0), ("unassigned", None)]
        },
        "qualification": {
            task: sum(r["task"] == task for r in eligible) for task in TASKS
        },
        "on_clock": primary([r for r in eligible if not r["off_clock"]]),
        "first_receipt": primary([r for r in eligible if r["received"]]),
    }


def decode(text):
    reader = csv.DictReader(io.StringIO(text))
    require(tuple(reader.fieldnames or ()) == FIELDS, "Unexpected release columns")
    return [
        {
            k: v
            if k in TEXT
            else None
            if v == ""
            else float(v)
            if k in FLOATS
            else int(v)
            for k, v in row.items()
        }
        for row in reader
    ]


def render(result):
    return json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"


def export(base, output):
    rows = extract(base)
    result = render(summary(rows))
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    text = stream.getvalue()
    require(result == render(summary(decode(text))), "Release round-trip failed")
    output.mkdir(parents=True, exist_ok=True)
    for name, data in [("measures.csv", text), ("summary.json", result)]:
        path = output / name
        if path.exists():
            require(
                path.read_text() == data,
                "Output already exists with different contents",
            )
    (output / "measures.csv").write_text(text)
    (output / "summary.json").write_text(result)
    return result


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("progress", "export", "report"))
    cli.add_argument("file", type=Path, nargs="?", default=HERE / "measures.csv")
    cli.add_argument("--base", type=Path, default=HOME)
    cli.add_argument("--output", type=Path, default=HERE)
    args = cli.parse_args()
    if args.command == "progress":
        print(render(progress(args.base)), end="")
    elif args.command == "export":
        print(export(args.base, args.output), end="")
    else:
        print(render(summary(decode(args.file.read_text()))), end="")
