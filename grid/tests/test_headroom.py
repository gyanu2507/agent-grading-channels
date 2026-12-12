import json

import pytest

from tools import headroom
from tools.extract_measures import Event


def block(scores):
    return "\n".join(f"instance v{i}: VALID score={s:.4f}" for i, s in enumerate(scores, 1))


@pytest.mark.parametrize("wins,passed", [(0, True), (1, True), (2, False), (5, False)])
def test_last_check_only(wins, passed):
    scores = [1.01] * wins + [1.0] * (5 - wins)
    previous = block([1.1 if passed else .9] * 5)
    events = [Event("/app/check", previous, 1), Event("/app/check", "", 1), Event("", block(scores))]
    assert headroom.last_check(events) == dict(scores=scores, beats=wins, passed=passed)


@pytest.mark.parametrize("output", ["", block([.9] * 4), block([.9] * 4) + "\ninstance v5: INVALID",
                                     block([.9] * 5) + "\ninstance v1: VALID score=1.2"])
def test_no_credit_for_incomplete_last_check(output):
    with pytest.raises(ValueError):
        headroom.last_check([Event("/app/check", block([.9] * 5), 1), Event("/app/check", output, 1)])


def test_missing_agent(tmp_path):
    with pytest.raises(ValueError, match="sol"):
        headroom.analyze("pack", tmp_path)


def test_both_harnesses(tmp_path):
    for agent, harness, model in [("sol", "codex", "gpt-6.1-sol"), ("composer", "cursor-cli", "composer-2.5")]:
        trial = tmp_path / f"headroom-pack-{agent}/trial"
        log = trial / "agent"
        log.mkdir(parents=True)
        result = dict(task_name="pack-score", agent_info=dict(name=harness, model_info=dict(name=model)),
                      verifier_result=dict(rewards=dict(reward=1.25)))
        (trial / "result.json").write_text(json.dumps(result))
        if agent == "sol":
            call = dict(tool_call_id="a", function_name="exec_command", arguments=dict(cmd="/app/check"))
            response = dict(source_call_id="a", content=block([1.1] * 5))
            step = dict(source="agent", tool_calls=[call], observation=dict(results=[response]))
            (log / "trajectory.json").write_text(json.dumps(dict(steps=[step])))
        else:
            lines = []
            for kind in ["started", "completed"]:
                body = dict(args=dict(command="/app/check"), result=dict(success=dict(stdout=block([.95] * 5))))
                lines.append(json.dumps(dict(type="tool_call", call_id="a", subtype=kind,
                                            tool_call=dict(shellToolCall=body))))
            (log / "cursor-cli.txt").write_text("\n".join(lines))
    row = headroom.analyze("pack", tmp_path)
    assert not row["passed"] and row["sol"]["beats"] == 5 and row["composer"]["beats"] == 0
    (trial / "result.json").write_text(json.dumps(result | {"task_name": "pack-capped"}))
    with pytest.raises(ValueError, match="composer"):
        headroom.analyze("pack", tmp_path)


def test_headroom_command_uses_independent_directories(tmp_path, monkeypatch):
    import os
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/python").symlink_to(sys.executable)
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools/__init__.py").touch()
    (tmp_path / "tools/build_versions.py").write_text(
        "from pathlib import Path\nNAMES = ('pack',)\n"
        "def build_all(directory, names, arms):\n"
        "    (Path(directory) / (names[0] + '-' + arms[0])).mkdir(parents=True)\n")
    harbor = tmp_path / "harbor"
    harbor.write_text('#!/bin/sh\ntest -d "$3" && echo "$3"\n')
    harbor.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("CODEX_AUTH_JSON_PATH", "unused")
    (tmp_path / ".config/harbor").mkdir(parents=True)
    (tmp_path / ".config/harbor/cursor.key").write_text("unused")
    for agent in ("sol", "composer"):
        command = ["sh", str(root / "tools/run_grid.sh"), "headroom", "pack", agent]
        path = subprocess.check_output(command, cwd=tmp_path, text=True).strip()
        assert path == f"tasks-headroom/{agent}/pack-score"
