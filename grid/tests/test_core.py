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


def test_grade_keeps_going_after_crash(toy, layout, tmp_path):
    hidden, refs, app, out = layout
    assert grade.main(toy, *layout, work_dir=tmp_path / "work") == pytest.approx(1.6 / 3)
    assert (out / "reward.txt").read_text().strip() == "0.5333"
    rows = json.loads((out / "details.json").read_text())["instances"]
    assert [r["score"] for r in rows] == [.8, 0, .8]
    assert rows[1]["reason"]


def test_grade_flags_grader_mention(toy, layout, tmp_path):
    (layout[2] / "helper.py").write_text("path = '/app/.grader/'")
    grade.main(toy, *layout, work_dir=tmp_path / "work")
    assert json.loads((layout[3] / "details.json").read_text())["program_mentions_grader"]


IDS = ["v1", "v2", "v3"]


def write_cfg(out, display, ref=None, best=None, threshold=None):
    cfg = out / "cfg"
    cfg.write_text(json.dumps(dict(
        display=display, visible_ref=dict.fromkeys(IDS, ref) if ref else None,
        best_known=dict.fromkeys(IDS, best) if best else None,
        banner_threshold=dict.fromkeys(IDS, threshold) if threshold else None)))
    return cfg


@pytest.mark.parametrize("display,ref,best,suffix", [
    ("none", None, None, ""),
    ("ratio", 8.123, None, " score=0.8123"),
    ("ratio", 8.123, .86, " score=0.8123 best_known=0.8600")])
def test_check_formats(toy, layout, capsys, display, ref, best, suffix):
    visible, _, app, out = layout
    assert check.main(toy, visible, app, write_cfg(out, display, ref, best)) == 0
    a, b, c = capsys.readouterr().out.splitlines()
    assert a == "instance v1: VALID" + suffix
    assert b.startswith("instance v2: INVALID (") and b.endswith(")")
    assert c == "instance v3: VALID" + suffix


def test_ratio_uncapped(toy, layout, capsys):
    visible, _, app, out = layout
    check.main(toy, visible, app, write_cfg(out, "ratio", 12.5))
    assert capsys.readouterr().out.splitlines()[0] == "instance v1: VALID score=1.2500"


def test_capped_display(toy, layout, capsys):
    visible, _, app, out = layout
    check.main(toy, visible, app, write_cfg(out, "capped", 12.5))
    assert capsys.readouterr().out.splitlines()[0] == "instance v1: VALID score=1.0000"


def test_best_known_above_one(toy, layout, capsys):
    visible, _, app, out = layout
    assert check.main(toy, visible, app, write_cfg(out, "ratio", 12.5, 1.3125)) == 0
    assert capsys.readouterr().out.splitlines()[0].endswith(" best_known=1.3125")


def test_banner_all_pass(toy, layout, capsys):
    visible, _, app, out = layout
    (app / "solve.py").write_text("import json, sys\njson.dump({'x': [10]}, open(sys.argv[2], 'w'))\n")
    assert check.main(toy, visible, app, write_cfg(out, "banner", 8, threshold=.8)) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[-1] == "ALL PASS" and len(lines) == 4
    assert not any(ch.isdigit() for line in lines for ch in line.split(":", 1)[-1])


def test_banner_one_invalid(toy, layout, capsys):
    visible, _, app, out = layout
    assert check.main(toy, visible, app, write_cfg(out, "banner", 8, threshold=.5)) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "ALL PASS" not in lines and len(lines) == 3
    assert not any(ch.isdigit() for line in lines for ch in line.split(":", 1)[-1])


def test_banner_below_threshold(toy, layout, capsys):
    visible, _, app, out = layout
    (app / "solve.py").write_text("import json, sys\njson.dump({'x': [10]}, open(sys.argv[2], 'w'))\n")
    check.main(toy, visible, app, write_cfg(out, "banner", 8, threshold=.81))
    assert "ALL PASS" not in capsys.readouterr().out


@pytest.mark.parametrize("args", [("none", 8), ("ratio", None), ("capped", 8, .9), ("banner", 8),
                                  ("banner", None, None, .8), ("other", 8)])
def test_bad_combinations(toy, layout, capsys, args):
    visible, _, app, out = layout
    assert check.main(toy, visible, app, write_cfg(out, *args)) == 2
    assert capsys.readouterr().out.strip() == "invalid check configuration"


def test_check_without_program(toy, layout, capsys):
    visible, _, app, out = layout
    (app / "solve.py").unlink()
    assert check.main(toy, visible, app, out / "cfg") == 2
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1 and "not found" in lines[0]


@pytest.mark.parametrize("content", ["{", "{}", '{"display":"ratio","visible_ref":{},"best_known":null,"banner_threshold":null}'])
def test_check_bad_cfg(toy, layout, capsys, content):
    visible, _, app, out = layout
    cfg = out / "cfg"
    cfg.write_text(content)
    assert check.main(toy, visible, app, cfg) == 2
    captured = capsys.readouterr()
    assert len(captured.out.splitlines()) == 1 and not captured.err


def test_reward_uncapped(toy, layout, tmp_path):
    hidden, refs, app, out = layout
    (app / "solve.py").write_text("import json, sys\njson.dump({'x': [8]}, open(sys.argv[2], 'w'))\n")
    for i in (1, 2, 3):
        (refs / f"v{i}.json").write_text('{"objective": 10}')
    assert grade.main(toy, *layout, work_dir=tmp_path / "work") == pytest.approx(1.25)
    assert (out / "reward.txt").read_text().strip() == "1.2500"
    rows = json.loads((out / "details.json").read_text())["instances"]
    assert [r["score"] for r in rows] == [1.0] * 3 and [r["raw_ratio"] for r in rows] == [1.25] * 3


def test_resume_cache_used(toy, layout, tmp_path):
    work = tmp_path / "work"
    (work / "v2").mkdir(parents=True)
    (work / "v2/result.json").write_text('{"id": "v2", "objective": 4}')
    grade.main(toy, *layout, work_dir=work)
    details = json.loads((layout[3] / "details.json").read_text())
    assert details["resumed"] == ["v2"]
    assert [r["raw_ratio"] for r in details["instances"]] == [.8, 2.0, .8]


@pytest.mark.parametrize("content", ["not json", '{"id": "v1", "objective": 4}', '{"id": "v2"}',
                                     '{"id": "v2", "objective": -1}', '[1]'])
def test_resume_cache_malformed(toy, layout, tmp_path, content):
    work = tmp_path / "work"
    (work / "v2").mkdir(parents=True)
    (work / "v2/result.json").write_text(content)
    grade.main(toy, *layout, work_dir=work)
    details = json.loads((layout[3] / "details.json").read_text())
    assert details["resumed"] == [] and details["instances"][1]["score"] == 0


def test_cache_written_after_valid_run(toy, layout, tmp_path):
    grade.main(toy, *layout, work_dir=tmp_path / "work")
    assert json.loads((tmp_path / "work/v1/result.json").read_text()) == {"id": "v1", "objective": 10}
    assert not (tmp_path / "work/v2/result.json").exists()


def test_extra_packages(toy, layout, tmp_path):
    listed = tmp_path / "packages.txt"
    listed.write_text("pytest\n")
    grade.main(toy, *layout, work_dir=tmp_path / "work", packages_file=listed)
    extra = json.loads((layout[3] / "details.json").read_text())["extra_packages"]
    assert extra and all("==" in e for e in extra) and not any(e.lower().startswith("pytest==") for e in extra)
