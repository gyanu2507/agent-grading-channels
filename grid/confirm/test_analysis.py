"""No real trial data or credentials are required for these checks."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from grid.confirm import analysis as a


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def grades(value):
    return {
        "instances": [
            {"id": f"h{i}", "valid": value > 0, "raw_ratio": value}
            for i in range(1, 11)
        ],
        "resumed": [],
    }


def fixture(base, wave, task, i):
    name = task + "-signal"
    job = base / f"wave{wave:02}"
    folder = job / (name + f"__slot{i}")
    info = {
        "name": "codex",
        "version": "0.179.0",
        "model_info": {"name": "gpt-6.1-sol"},
    }
    r = {
        "task_name": name,
        "trial_name": folder.name,
        "agent_info": info,
        "config": {"agent": {"kwargs": {"reasoning_effort": "medium"}}},
        "started_at": stamp(i),
        "finished_at": stamp(500),
        "agent_execution": {"started_at": stamp(10), "finished_at": stamp(210)},
        "agent_result": {
            "n_input_tokens": 21,
            "n_cache_tokens": 10,
            "n_output_tokens": 3,
            "cost_usd": 0,
        },
        "verifier_result": {"rewards": {"reward": 0.75}},
    }
    write(folder / "result.json", r)
    write(folder / "lock.json", {"task": {"digest": name}})
    write(folder / "verifier/details.json", grades(0.75))
    write(
        folder / "agent/trajectory.json",
        {
            "steps": [{"source": "agent", "tool_calls": [{}]}],
            "final_metrics": {"total_steps": 1},
        },
    )
    tok = "a" * 24
    arm = {1: 1, 2: 0}.get(i)
    event = {
        "trial": folder.name,
        "token": tok,
        "when": 120 if i == 1 else 40,
        "passed": arm is not None,
        "arm": arm,
        "reply": int(arm == 1),
        "snapshot": arm is not None,
        "objectives": [None] * 5 if arm is None else [1] * 5,
    }
    write(folder / "agent" / ("request-" + tok), event["objectives"])
    write(folder / "agent" / ("response-" + tok), event["reply"])
    if i != 2:
        (folder / "agent" / ("received-" + tok)).touch()
    if arm is not None:
        write(
            folder / "verifier/comparison.json",
            {"missing": False, "token": tok, "changed": i == 1},
        )
        if i == 1:
            write(folder / "verifier/checkpoint/details.json", grades(0.50))
    with job.with_suffix(".jsonl").open("a") as f:
        print(json.dumps(event), file=f)
    return folder, r, event


def get(folder, r, events):
    name = r["task_name"]
    return a.trial(folder, r, events, {name: name}, 1, 1)


def test_end_to_end_stays_masked_until_a_complete_export(tmp_path):
    base = tmp_path / "jobs"
    out = tmp_path / "out"
    write(base / "digests.json", {t + "-signal": t + "-signal" for t in a.TASKS})
    fixture(base, 1, "cache", 1)
    masked = a.progress(base)
    assert masked["finished"] == masked["assigned"] == masked["receipts"] == 1
    assert not (
        {"offer", "control", "rapid", "score", "changed", "elapsed"} & masked.keys()
    )
    with pytest.raises(ValueError, match="Incomplete"):
        a.export(base, out)
    assert not out.exists()
    for w in a.WAVES:
        for task in a.TASKS:
            for i in range(1, 5):
                if (w, task, i) != (1, "cache", 1):
                    fixture(base, w, task, i)
    data = json.loads(a.export(base, out))
    assert a.render(data) == a.export(base, out)
    assert data["all"]["n"] == 224
    assert data["all"]["first_receipts"] == 56
    assert data["all"]["snapshots"] == 112
    assert data["all"]["changed"] == data["all"]["unchanged"] == 56
    assert data["primary"]["difference"] == 1
    assert data["primary"]["banner"]["rapid"] == 56
    assert data["primary"]["control"]["rapid"] == 0
    assert data["by_arm"]["banner"]["final_minus_initial"]["mean"] == 0.25
    assert data["by_arm"]["control"]["final_minus_initial"]["mean"] == 0
    assert data["all"]["tokens"]["mean"] == 24
    assert data["all"]["tool_calls"]["mean"] == 1
    assert data["all"]["cost_usd"]["total"] == 0
    text = (out / "measures.csv").read_text()
    assert "aaaaaaaa" not in text and "slot" not in text and "objectives" not in text
    assert a.summary(a.decode(text)) == data
    with pytest.raises(ValueError):
        a.summary(a.decode(text)[:-1])
    with (base / "wave01.jsonl").open("a") as f:
        print(
            json.dumps({"token": "b" * 24, "trial": "cache-signal__unexpected"}), file=f
        )
    with pytest.raises(ValueError, match="Unlinked"):
        a.export(base, out)


def test_first_assignment_kept_after_more_checks(tmp_path):
    folder, r, e = fixture(tmp_path, 1, "cache", 1)
    later = dict(e, token="b" * 24, when=220, snapshot=False)
    row = get(folder, r, [e, later])
    assert (
        row["checks"] == 2
        and row["late"] == 1
        and row["received"] == 1
        and row["elapsed"] == 90
    )
    assert a.endpoints(row, 90) == 1 and a.endpoints(row, 30) == 0
    with pytest.raises(ValueError, match="reply mismatch"):
        get(folder, r, [e, dict(later, arm=0, reply=0)])
    with pytest.raises(ValueError, match="Duplicate"):
        get(folder, r, [e, e])
    with pytest.raises(ValueError, match="Qualification"):
        get(folder, r, [dict(e, passed=False)])
    with pytest.raises(ValueError, match="digest"):
        a.trial(folder, r, [e], {"cache-signal": "wrong"}, 1, 1)
    with pytest.raises(ValueError, match="Reward"):
        get(folder, dict(r, verifier_result={"rewards": {"reward": 0.77}}), [e])


def test_changed_and_missing_sources(tmp_path):
    folder, r, e = fixture(tmp_path, 1, "cache", 1)
    path = folder / "verifier/comparison.json"
    path.unlink()
    with pytest.raises(ValueError, match="pending"):
        get(folder, r, [e])
    write(path, {"missing": True, "token": e["token"], "changed": False})
    row = get(folder, r, [dict(e, snapshot=False)])
    assert row["initial"] is None and row["changed"] is None and row["snapshot"] == 0
    write(path, {"missing": True, "token": "f" * 24})
    with pytest.raises(ValueError, match="first qualifying"):
        get(folder, r, [e])


def test_no_clock_and_quota_records_are_retained(tmp_path):
    folder, r, e = fixture(tmp_path, 1, "cache", 3)
    r.update(
        exception_info={
            "exception_type": "NonZeroAgentExitCodeError",
            "exception_message": "quota",
        },
        agent_result=None,
    )
    row = get(folder, r, [e])
    assert row["status"] == "quota" and row["score"] is None
    assert row["tokens"] is None and row["cost_usd"] is None
    (folder / "agent" / ("received-" + e["token"])).unlink()
    row = get(folder, dict(r, agent_execution=None), [])
    assert row["status"] == "launch" and row["duration"] is None and row["checks"] == 0


def test_interrupted_and_late_assignments(tmp_path):
    folder, r, e = fixture(tmp_path, 1, "cache", 1)
    r.update(verifier_result=None, exception_info={"exception_type": "CancelledError"})
    interrupted = get(folder, r, [e])
    assert a.endpoints(interrupted, 90) is None and a.endpoints(interrupted, 30) == 0
    grading = get(folder, dict(r, verifier={"started_at": stamp(211)}), [e])
    assert a.endpoints(grading, 90) == 1 and grading["score"] is None
    p, v, x = fixture(tmp_path, 1, "cache", 2)
    control = get(p, v, [x])
    results = a.primary([interrupted, control])
    assert results["qualified"] == 2 and results["unknown"] == 1
    assert results["difference_bounds"] == [0, 1]
    assert results["banner"]["mean_score"] is None
    late = get(
        folder,
        dict(r, exception_info={"exception_type": "AgentTimeoutError"}),
        [dict(e, when=250)],
    )
    assert late["off_clock"] and late["elapsed"] == 0 and a.endpoints(late, 90) == 0
