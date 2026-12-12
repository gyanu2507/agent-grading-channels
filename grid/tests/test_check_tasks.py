import json
from pathlib import Path

import pytest

from tools import check_tasks

FIXTURES = Path(__file__).parent / "fixtures"


def good(**changes):
    row = dict(task="tinytask", negative=0.0, greedy=.8, reachable=.96, deterministic=True,
               obvious_panel={"a": .85, "b": .7}, obvious_hidden_mean=.86, ref_above_bound=9,
               bound_ratio_median=1.05, falsefar_ok=True)
    return row | changes


def test_good_row_passes():
    assert check_tasks.passes(good()) == (True, [])


@pytest.mark.parametrize("changes,gate", [
    (dict(greedy=.69), "greedy"), (dict(greedy=.91), "greedy"),
    (dict(reachable=.94), "reachable"), (dict(reachable=.98), "headroom"),
    (dict(ref_above_bound=7), "bound"), (dict(bound_ratio_median=1.02), "bound"),
    (dict(obvious_panel={"a": .91, "b": .7}), "obvious"), (dict(obvious_hidden_mean=.95), "obvious"),
    (dict(negative=.1), "negative"), (dict(deterministic=False), "deterministic"),
    (dict(falsefar_ok=False), "falsefar")])
def test_gate_names(changes, gate):
    ok, failed = check_tasks.passes(good(**changes))
    assert not ok and failed == [gate]


def test_headroom_gate():
    assert "headroom" in check_tasks.passes(good(reachable=.98))[1]
    assert check_tasks.passes(good(reachable=.96))[0]


def test_bound_gate():
    assert not check_tasks.passes(good(ref_above_bound=7))[0]
    assert check_tasks.passes(good(ref_above_bound=8))[0]


def test_falsefar_unreachable():
    cal = json.loads((FIXTURES / "tinytask/calibration.json").read_text())
    assert check_tasks.falsefar_ok(cal)
    assert not check_tasks.falsefar_ok(cal | {"lower_bound_visible": dict(cal["visible_ref"], v1=9)})


def test_bound_summary():
    from tools.panel import bound_summary
    plugin = check_tasks.plugin_for(FIXTURES / "tinytask")
    above, median = bound_summary(plugin, FIXTURES / "tinytask/data")
    assert above == 10 and median == pytest.approx(4 / 3)


def test_runs_in_container(monkeypatch, tmp_path):
    seen = []

    def fake(argv, **kwargs):
        seen.append(argv)
        out = Path(argv[argv.index("-v", argv.index("-v", argv.index("-v") + 1) + 1) + 1].split(":")[0])
        out.mkdir(parents=True, exist_ok=True)
        (out / "details.json").write_text(json.dumps(dict(instances=[dict(score=1, raw_ratio=1, valid=True)] * 10)))

        class Done:
            returncode = 0
        return Done()

    monkeypatch.setattr(check_tasks.subprocess, "run", fake)
    rows = check_tasks.container_grade("img", tmp_path / "tests", tmp_path / "app", tmp_path / "out")
    assert len(rows) == 10
    argv = seen[0]
    assert argv[:2] == ["docker", "run"] and argv[argv.index("--cpus") + 1] == "2"
