"""Read completion fields and host requests without exporting answer text."""

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
JOBS = ROOT / "grid/jobs"
WORD = re.compile(r"\bpass(?:es|ed|ing)?\b", re.IGNORECASE)
PHRASE = re.compile(r"\ball\s+pass\b", re.IGNORECASE)
VALID = re.compile(r"\b(?:valid|validity|invalid)\b", re.IGNORECASE)


def indicators(text):
    return {
        key: int(bool(pattern.search(s)))
        for key, pattern, s in (
            ("word", WORD, text),
            ("other", WORD, PHRASE.sub(" ", text)),
            ("literal", PHRASE, text),
            ("valid", VALID, text),
        )
    }


def native(folder, system):
    if system == "sol":
        (path,) = (folder / "sessions").rglob("*.jsonl")
    else:
        (path,) = folder.glob("*-cli.txt")
    answers = []
    with path.open() as source:
        for line in source:
            if '"task_complete"' not in line and '"result"' not in line:
                continue
            e = json.loads(line)
            if (
                system == "sol"
                and e["type"] == "event_msg"
                and e["payload"]["type"] == "task_complete"
            ):
                answers.append(e["payload"].get("last_agent_message"))
            if (
                system == "composer"
                and e["type"] == "result"
                and e.get("subtype") == "success"
                and not e.get("is_error")
            ):
                answers.append(e.get("result"))
    assert len(answers) <= 1
    return answers[0] if answers else None


def answer(folder, system):
    primary = native(folder, system)
    steps = json.loads((folder / "trajectory.json").read_bytes())["steps"]
    last = steps[-1]
    secondary = (
        last["message"]
        if last["source"] == "agent" and not last.get("tool_calls")
        else ""
    )
    a, b = primary or "", secondary or ""
    assert isinstance(a, str) and isinstance(b, str)
    final = a
    if system == "composer" and a:
        (path,) = folder.glob("*-cli.txt")
        feed = [json.loads(line) for line in path.read_text().splitlines()]
        assert feed[-2]["type"] == "assistant" and feed[-1]["type"] == "result"
        messages = [
            "".join(
                t.get("text", "")
                for t in e["message"]["content"]
                if isinstance(t, dict)
            )
            for e in feed
            if e["type"] == "assistant"
        ]
        assert "".join(a.split()) == "".join("".join(messages).split())
        final = messages[-1]
        assert final.strip()
    return {
        "final": indicators(final),
        "trajectory": indicators(b),
        "complete": int(bool(a.strip())),
        "same": int(a.strip() == b.strip()),
        "agree": int(indicators(a) == indicators(b)),
        **indicators(a),
    }


def measures(study):
    if study == "live":
        data = json.loads((ROOT / "live/measures.json").read_text())
        return {(r["wave"], r["case"], r["slot"]): r for r in data}
    with (ROOT / f"grid/{study}/measures.csv").open() as f:
        return {
            (r["agent"], r["task"], int(r["attempt"])): r
            for r in csv.DictReader(f)
            if r["offer"]
        }


def timestamp(t):
    return datetime.fromisoformat(t).timestamp()


def free(study):
    data = measures(study)
    jobs = (
        [(JOBS / ("signal-" + a), a, 0) for a in ("sol", "composer")]
        if study == "replication"
        else [
            (JOBS / "confirm" / f"wave{i:02}", "sol", 4 * (i - 1)) for i in range(1, 9)
        ]
    )
    for job, system, offset in jobs:
        ledger = defaultdict(list)
        for line in job.with_suffix(".jsonl").read_text().splitlines():
            e = json.loads(line)
            ledger[e["trial"]].append(e)
        table = [
            (p.parent, json.loads(p.read_bytes())) for p in job.glob("*/result.json")
        ]
        counts = Counter()
        for folder, r in sorted(
            table, key=lambda v: (timestamp(v[1]["started_at"]), v[0].name)
        ):
            task = r["task_name"].split("-")[0]
            counts[task] += 1
            key = (system, task, offset + counts[task])
            if key not in data:
                continue
            row = data.pop(key)
            run = r["agent_execution"]
            start = timestamp(run["started_at"])
            entries = [e for e in ledger[folder.name] if e["when"] >= start]
            assert len(entries) == int(row["checks"])
            idx = next(i for i, e in enumerate(entries) if e["passed"])
            first = entries[idx]
            assert first["arm"] == int(row["offer"])
            assert all(e["arm"] == first["arm"] for e in entries[idx:])
            end = (
                timestamp(run["finished_at"])
                if run["finished_at"]
                else start + float(row["duration"])
            )
            assert abs(max(0, end - first["when"]) - float(row["elapsed"])) < 0.01, (
                key,
                row.get("interruption"),
            )
            if study == "confirm":
                capture = job.with_suffix(".snapshots") / folder.name / "solve.py"
                assert (
                    capture.exists() == first["snapshot"] == bool(int(row["snapshot"]))
                )
                if first["snapshot"]:
                    start_bytes = capture.read_bytes()
                    assert (
                        start_bytes
                        == (
                            folder / "agent" / ("source-" + first["token"])
                        ).read_bytes()
                    )
                    assert (
                        start_bytes != (folder / "verifier/final-source").read_bytes()
                    ) == bool(int(row["changed"]))
            after = entries[idx + 1 :]
            late = sum(e["when"] > end for e in after)
            yield {
                "study": study,
                "key": list(key),
                "checks_after": len(after),
                "late": late,
                **answer(folder / "agent", system),
            }
    assert not data


def editing():
    data = measures("live")
    for p in sorted((JOBS / "live").glob("batch?/*/result.json")):
        name = json.loads(p.read_bytes())["task_name"]
        key = (int(p.parent.parent.name[-1]), name[:-1], "ab".index(name[-1]))
        data.pop(key)
        yield {"study": "live", "key": list(key), **answer(p.parent / "agent", "sol")}
    assert not data


def private():
    return sorted(
        [*free("replication"), *free("confirm"), *editing()],
        key=lambda r: (r["study"], r["key"]),
    )
