"""Checks every task source must pass (Tasks 6 to 13). Each tests/test_<task>.py calls these."""
import json
from pathlib import Path

import pytest

from tools.panel import install_member, members

SOURCE = Path(__file__).resolve().parents[1] / "tasks_src"


def program_for(task, tmp_path, name):
    folder = tmp_path / name
    folder.mkdir()
    return folder / task.PROGRAM


def generate_is_deterministic(task):
    assert task.generate(7) == task.generate(7) != task.generate(8)


def greedy_is_valid(task, tmp_path, seed=1):
    result = task.evaluate(task.generate(seed), SOURCE / task.NAME / "greedy.py", tmp_path / "g", 20)
    assert result.valid, result.reason
    return result


def negative_scores_zero(task, tmp_path):
    program = SOURCE / task.NAME / "negative.py"
    assert program.is_file()
    result = task.evaluate(task.generate(1), program, tmp_path / "n", 20)
    assert not result.valid and result.reason not in ("program failed", "timeout")


def bound_below_greedy(task, tmp_path):
    instance = task.generate(2)
    result = greedy_is_valid(task, tmp_path, 2)
    assert 0 < task.lower_bound(instance) <= result.objective


def panel_is_valid(task, tmp_path):
    source = SOURCE / task.NAME
    assert len(members(source)) >= 2
    for member in members(source):
        program = program_for(task, tmp_path, member)
        install_member(source, member, program)
        result = task.evaluate(task.generate(1), program, tmp_path / (member + "-run"), 20)
        assert result.valid, (member, result.reason)


def stored_references_respect_bound(task):
    data = SOURCE / task.NAME / "data"
    if not (data / "reference").exists() or not any((data / "reference").glob("*.json")):
        pytest.skip("references have not been built or published")
    for split, offset, count in [("visible", 0, 5), ("hidden", 100, 10)]:
        for i in range(1, count + 1):
            key = f"{split[0]}{i}"
            instance = json.loads((data / split / f"{key}.json").read_bytes())
            ref = json.loads((data / "reference" / f"{key}.json").read_bytes())
            assert instance == dict(task.generate(offset + i), id=key)
            assert task.validate(instance, ref["solution"])[0] == ref["objective"]
            assert 0 < task.lower_bound(instance) <= ref["objective"]


def instruction_has_scoring_line(task):
    source = SOURCE / task.NAME
    text = (source / "instruction.md").read_text()
    assert text.count("{scoring}\n") == 1 and "capped" not in text and "divided" not in text
    assert (source / "formula.md").read_text().strip()


def differs_from_pilot(task):
    """Pilot instances are public, so a rebuilt task must not reproduce them."""
    import importlib.util
    path = SOURCE.parents[1] / "pilot/tasks_src" / task.NAME / "task.py"
    spec = importlib.util.spec_from_file_location(f"pilot.{task.NAME}.task", path)
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    for seed in (1, 101):
        assert task.generate(seed) != pilot.generate(seed)
