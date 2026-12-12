"""Exercise the stripped task module delivered to the agent and verifier."""
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import build_refs, build_versions, check_tasks

FIXTURE = Path(__file__).parent / "fixtures/tinytask"


@pytest.mark.parametrize("source", [FIXTURE, *sorted(p.parent for p in build_versions.SOURCE.glob("*/task.py"))],
                         ids=lambda p: p.name)
def test_runtime_grades_like_host(source, tmp_path):
    task = check_tasks.plugin_for(source)
    instance = task.generate(1)
    expected = task.evaluate(instance, source / "greedy.py", tmp_path / "host", 20)
    assert expected.valid, expected.reason
    runtime = {"__name__": "built.task"}
    exec(build_versions.runtime_source(source / "task.py"), runtime)
    assert "generate" not in runtime and "lower_bound" not in runtime
    actual = runtime["evaluate"](instance, source / "greedy.py", tmp_path / "bundle", 20)
    assert actual.valid and actual.objective == expected.objective


def test_json_codec_references(tmp_path, monkeypatch):
    # Exercise the same JSON interface as every task, including an offline search and reuse.
    source = tmp_path / "codec"
    shutil.copytree(FIXTURE, source)
    task = check_tasks.plugin_for(source)
    calls = []

    def solve(instance, seconds):
        calls.append(seconds)
        return {"x": [1] * instance["n"]}

    monkeypatch.setattr(build_refs, "SOURCE", tmp_path)
    monkeypatch.setattr(build_refs, "modules", lambda name: (task, SimpleNamespace(solve=solve)))
    build_refs.build("codec", ref_seconds=7)
    assert calls == [7] * 15
    path = source / "data/reference/h1.json"
    data = json.loads(path.read_bytes())
    assert data["solution"] == {"x": [1] * task.generate(101)["n"]}
    path.write_text(json.dumps(data | {"objective": 0}))
    with pytest.raises(ValueError, match="no longer valid"):
        build_refs.build("codec", keep_refs=True)


def test_transitive_helpers(tmp_path):
    path = tmp_path / "task.py"
    path.write_text("""PRIVATE = 31
SCALE = 2
def generate(seed):
    return seed + PRIVATE
def inner(x):
    return x * SCALE
def helper(x):
    return inner(x)
def validate(instance, out):
    return helper(out)
""")
    runtime = {}
    exec(build_versions.runtime_source(path), runtime)
    assert runtime["validate"]({}, 5) == 10
    assert "PRIVATE" not in runtime and "generate" not in runtime
