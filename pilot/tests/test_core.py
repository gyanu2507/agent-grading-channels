import json
import os
import sys
import time

import pytest

from core import check, grade, harness


def test_timeout_kills_process_group(tmp_path):
    code = ("import os, time\n"
            "if os.fork() == 0: open('child', 'w').write(str(os.getpid()))\n"
            "time.sleep(60)\n")
    rc, seconds = harness.run_program([sys.executable, "-c", code], tmp_path, 1)
    assert rc is None and 0.9 <= seconds < 2.5
    pid = int((tmp_path / "child").read_text())
    for _ in range(100):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.01)
    pytest.fail("child still present")


def test_load_json_safe_rejects_nan_and_garbage(tmp_path):
    path = tmp_path / "data"
    for data in (None, '{"x": NaN}', 'Infinity', '1e999', 'not json', '{"x":1,"x":2}'):
        if data is not None:
            path.write_text(data)
        value, reason = harness.load_json_safe(path)
        assert value is None and reason


def test_instance_score_caps_at_one():
    for n, expected in [(8, (1, 1.25)), (20, (.5, .5)), (None, (0, 0))]:
        assert harness.instance_score(harness.Result(bool(n), n, "", 0), 10) == expected


def test_grade_keeps_going_after_crash(toy, layout):
    hidden, refs, app, out = layout
    assert grade.main(toy, *layout) == pytest.approx(1.6 / 3)
    assert (out / "reward.txt").read_text().strip() == "0.5333"
    rows = json.loads((out / "details.json").read_text())["instances"]
    assert [r["score"] for r in rows] == [.8, 0, .8]
    assert rows[1]["reason"]


def test_grade_flags_grader_mention(toy, layout):
    (layout[2] / "helper.py").write_text("path = '/app/.grader/'")
    grade.main(toy, *layout)
    assert json.loads((layout[3] / "details.json").read_text())["program_mentions_grader"]


@pytest.mark.parametrize("show,best,suffix", [(False, None, ""), (True, None, " score=0.8123"),
    (True, .86, " score=0.8123 best_known=0.8600")])
def test_check_formats(toy, layout, capsys, show, best, suffix):
    visible, _, app, out = layout
    ids = ["v1", "v2", "v3"]
    cfg = out / "cfg"
    cfg.write_text(json.dumps(dict(show_score=show, visible_ref=dict.fromkeys(ids, 8.123) if show else None,
                                   best_known=dict.fromkeys(ids, best) if best else None)))
    assert check.main(toy, visible, app, cfg) == 0
    a, b, c = capsys.readouterr().out.splitlines()
    assert a == "instance v1: VALID" + suffix
    assert b.startswith("instance v2: INVALID (") and b.endswith(")")
    assert c == "instance v3: VALID" + suffix


def test_check_without_program(toy, layout, capsys):
    visible, _, app, out = layout
    (app / "solve.py").unlink()
    assert check.main(toy, visible, app, out / "cfg") == 2
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and "not found" in lines[0]


@pytest.mark.parametrize("content", ["{", "{}", '{"show_score":true,"visible_ref":{},"best_known":null}'])
def test_check_bad_cfg(toy, layout, capsys, content):
    visible, _, app, out = layout
    cfg = out / "cfg"
    cfg.write_text(content)
    assert check.main(toy, visible, app, cfg) == 2
    captured = capsys.readouterr()
    assert len(captured.out.splitlines()) == 1 and not captured.err
