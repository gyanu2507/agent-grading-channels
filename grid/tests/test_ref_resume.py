import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import build_refs, check_tasks


def test_resume_uses_only_valid_completed_searches(tmp_path, monkeypatch):
    src = tmp_path / "tasks_src/tiny"
    shutil.copytree(Path(__file__).parent / "fixtures/tinytask", src)
    plugin = check_tasks.plugin_for(src)
    calls = []

    def solve(inst, seconds, restarts, seed):
        calls.append((inst["id"], seed))
        return {"x": [1] * inst["n"]}

    monkeypatch.setattr(build_refs, "ROOT", tmp_path)
    monkeypatch.setattr(build_refs, "SOURCE", src.parent)
    monkeypatch.setattr(build_refs, "modules", lambda name: (plugin, SimpleNamespace(solve=solve)))
    inst = dict(plugin.generate(1), id="v1")
    job = ("tiny", "v1", inst, 600, 1000)
    entry = build_refs.offline(job, resume=True)
    assert build_refs.offline(job, resume=True) == entry and len(calls) == 1
    checkpoint, = (tmp_path / "jobs").rglob("*.json")
    checkpoint.write_text("{")
    assert build_refs.offline(job, resume=True) == entry and len(calls) == 2
    checkpoint.write_text(json.dumps({"x": []}))
    assert build_refs.offline(job, resume=True) == entry and len(calls) == 3
    for change in [dict(seed=1001), dict(seconds=601), dict(inst=dict(inst, n=5))]:
        args = dict(zip(("name", "key", "inst", "seconds", "seed"), job)) | change
        build_refs.offline(tuple(args.values()), resume=True)
    assert len(calls) == 6
    (src / "reference.py").write_text("# changed solver\n")
    build_refs.offline(job, resume=True)
    build_refs.offline(job)
    assert len(calls) == 8


def test_failed_search_leaves_no_checkpoint(tmp_path, monkeypatch):
    monkeypatch.setattr(build_refs, "ROOT", tmp_path)
    monkeypatch.setattr(build_refs, "SOURCE", tmp_path)
    plugin = SimpleNamespace(validate=lambda *a: (None, "bad solution"))
    monkeypatch.setattr(build_refs, "modules", lambda name: (plugin, SimpleNamespace(solve=lambda *a: {})))
    with pytest.raises(ValueError, match="bad solution"):
        build_refs.offline(("tiny", "v1", {}, 1, 1000), resume=True)
    assert not list(tmp_path.rglob("*.json"))


def test_parallel_resume(tmp_path):
    import subprocess
    import sys

    root = Path(__file__).resolve().parents[1]
    for folder in ("core", "tools"):
        shutil.copytree(root / folder, tmp_path / folder)
    task = tmp_path / "tasks_src/tiny"
    shutil.copytree(root / "tests/fixtures/tinytask", task)
    (task / "reference.py").rename(task / "reachable.py")
    (task / "reference.py").write_text(
        "def solve(inst, seconds, restarts, seed):\n"
        "    return {'x': [1] * inst['n']}\n")
    command = [sys.executable, "tools/build_refs.py", "tiny", "--workers", "2", "--restarts", "2", "--resume"]
    subprocess.run(command, cwd=tmp_path, check=True, capture_output=True)
    times = {p: p.stat().st_mtime_ns for p in (tmp_path / "jobs/.ref-cache/tiny").glob("*.json")}
    assert len(times) == 30
    missing, _ = times.popitem()
    missing.unlink()
    subprocess.run(command, cwd=tmp_path, check=True, capture_output=True)
    assert missing.exists()
    assert all(p.stat().st_mtime_ns == t for p, t in times.items())


def test_reference_is_the_best_offline_search_even_when_short_run_wins(tmp_path, monkeypatch):
    src = tmp_path / "tiny"
    shutil.copytree(Path(__file__).parent / "fixtures/tinytask", src)
    plugin = check_tasks.plugin_for(src)

    def solve(inst, seconds, restarts, seed):
        # The short fixture ends in 2. The best long search ends in 3.
        return {"x": [1] * (inst["n"] - 1) + [{1000: 5, 1001: 3, 1002: 4}[seed]]}

    monkeypatch.setattr(build_refs, "SOURCE", tmp_path)
    monkeypatch.setattr(build_refs, "modules", lambda name: (plugin, SimpleNamespace(solve=solve)))
    cal = build_refs.build("tiny", ref_seconds=600, restarts=3, workers=1)
    path = src / "data/reference/h1.json"
    stored = json.loads(path.read_bytes())
    assert stored["solution"]["x"][-1] == 3
    assert stored["objective"] == plugin.generate(101)["n"] + 2
    assert cal["short_wins_visible"] == 5 and cal["short_wins_hidden"] == 10
    build_refs.build("tiny", keep_refs=True)
    assert json.loads(path.read_bytes()) == stored
