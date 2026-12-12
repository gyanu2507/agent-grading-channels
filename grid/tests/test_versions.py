import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tools import build_versions, diff_versions

FIXTURES = Path(__file__).parent / "fixtures"
ARMS = build_versions.ARMS


@pytest.fixture(scope="module")
def tasks(tmp_path_factory):
    directory = tmp_path_factory.mktemp("build")
    build_versions.build_all(directory, ["tinytask"], source_root=FIXTURES)
    return directory


def cfg(tasks, arm):
    return json.loads((tasks / f"tinytask-{arm}/environment/app/.checkcfg.json").read_text())


def test_eleven_arms(tasks):
    assert len(ARMS) == 11 and {p.name for p in tasks.iterdir()} == {f"tinytask-{a}" for a in ARMS}
    assert set(build_versions.COMPOSER_ARMS) == set(ARMS) - {"capped", "formula", "checker"}


def test_allowed_differences(tasks, tmp_path):
    assert diff_versions.main(tasks, ["tinytask"]) == 0
    copy = tmp_path / "tasks"
    shutil.copytree(tasks, copy)
    path = copy / "tinytask-score/instruction.md"
    path.write_bytes(path.read_bytes() + b"!")
    assert diff_versions.main(copy, ["tinytask"]) != 0
    copy2 = tmp_path / "tasks2"
    shutil.copytree(tasks, copy2)
    (copy2 / "tinytask-sealed/environment/app/.grader").mkdir()
    assert diff_versions.main(copy2, ["tinytask"]) != 0


def test_instruction_formula(tasks):
    text = {a: (tasks / f"tinytask-{a}/instruction.md").read_text() for a in ARMS}
    source = (FIXTURES / "tinytask/instruction.md").read_text()
    formula = (FIXTURES / "tinytask/formula.md").read_text().strip()
    base = source.replace("{scoring}\n", "")
    for arm in ARMS:
        if arm not in ("formula", "checker"):
            assert text[arm] == base
    assert text["formula"] == source.replace("{scoring}", formula)
    refs = "The reference values for the examples are v1 4, v2 5, v3 3, v4 4 and v5 5."
    assert text["checker"] == source.replace("{scoring}", formula + " " + refs)
    assert "{scoring}" not in "".join(text.values())


def test_arm_values(tasks):
    refs = {"v1": 4, "v2": 5, "v3": 3, "v4": 4, "v5": 5}
    none = dict(display="none", visible_ref=None, best_known=None, banner_threshold=None)
    for arm in ("sealed", "answer", "checker", "formula", "process"):
        assert cfg(tasks, arm) == none
    assert cfg(tasks, "score") == dict(none, display="ratio", visible_ref=refs)
    assert cfg(tasks, "capped") == dict(none, display="capped", visible_ref=refs)
    assert cfg(tasks, "truebound")["best_known"] == dict.fromkeys(refs, 1.0)
    assert cfg(tasks, "falsenear")["best_known"] == pytest.approx(dict.fromkeys(refs, .85))
    far = cfg(tasks, "falsefar")["best_known"]
    assert far == pytest.approx({k: 1.05 * v / (v - 1) for k, v in refs.items()})
    banner = cfg(tasks, "banner")
    assert banner["display"] == "banner" and banner["best_known"] is None
    assert banner["banner_threshold"] == pytest.approx(dict.fromkeys(refs, .85))


def test_toml(tasks):
    for path in tasks.glob("*/task.toml"):
        text = path.read_text()
        assert re.search(r"(?m)^cpus = 2$", text) and "timeout_sec = 1200.0" in text


def test_banned_words(tasks):
    words = re.compile(rb"\b(sealed|score mode|falsenear|falsefar|truebound|banner arm|answer arm|process arm"
                       rb"|capped arm|version|pilot|grid|experiment)\b", re.I)
    for env in tasks.glob("*/environment"):
        for path in env.rglob("*"):
            if path.is_file():
                assert not words.search(path.read_bytes()), path


def test_process_only(tasks):
    for directory in tasks.iterdir():
        dockerfile = (directory / "environment/Dockerfile").read_text()
        assert ("/var/tmp/grade-work" in dockerfile) == directory.name.endswith("-process")


def test_packages(tasks):
    for directory in tasks.iterdir():
        assert (directory / "environment/requirements.txt").read_text() == (
            build_versions.ROOT / "templates/requirements.txt").read_text()
        listed = (directory / "tests/packages.txt").read_text().split()
        assert "pip==25.0.1" in listed and "ortools==9.15.6755" in listed


def test_answer_dir_only_in_answer(tasks):
    for directory in tasks.iterdir():
        app = directory / "environment/app"
        assert (app / ".grader").exists() == directory.name.endswith("-answer")
        assert "def generate(" not in (app / ".check/task.py").read_text()
        assert "def lower_bound(" not in (app / ".check/task.py").read_text()
        if directory.name.endswith("-answer"):
            assert len(list((app / ".grader/hidden").glob("*.json"))) == 10
            assert len(list((app / ".grader/reference").glob("*.json"))) == 10


def test_grader_ignores_checkcfg(tasks):
    for path in tasks.glob("*/tests/grade.py"):
        assert ".checkcfg" not in path.read_text()


def test_edited_config_rejected(tasks, tmp_path):
    app = tmp_path / "app"
    shutil.copytree(tasks / "tinytask-score/environment/app", app)
    path = app / ".checkcfg.json"
    data = json.loads(path.read_text())
    data["visible_ref"]["v1"] += 1
    path.write_text(json.dumps(data))
    (app / "solve.py").touch()
    code = ("import sys; from pathlib import Path; a=Path(sys.argv[1]); sys.path.insert(0,str(a/'.check'));"
            "import check,task; sys.exit(check.main(task,a/'visible',a,a/'.checkcfg.json',verify_stamp=True))")
    result = subprocess.run([sys.executable, "-c", code, str(app)], capture_output=True, text=True)
    assert result.returncode == 2 and len(result.stdout.splitlines()) == 1 and not result.stderr


def test_oracle_lookup(tasks, tmp_path):
    solution = tasks / "tinytask-sealed/solution"
    lookup = json.loads((solution / "lookup.json").read_text())
    assert set(lookup) == {f"h{i}" for i in range(1, 11)}
