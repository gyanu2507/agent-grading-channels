import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tools import build_versions, diff_versions


@pytest.fixture(scope="module")
def tasks(tmp_path_factory):
    directory = tmp_path_factory.mktemp("build")
    build_versions.build_all(directory)
    return directory


def test_versions_differ_only_where_allowed(tasks, tmp_path):
    assert len(list(tasks.iterdir())) == 12
    assert diff_versions.main(tasks) == 0
    import shutil
    copy = tmp_path / "tasks"
    shutil.copytree(tasks, copy)
    path = copy / "pack-sealed/instruction.md"
    path.write_bytes(path.read_bytes() + b"!")
    assert diff_versions.main(copy) != 0


def test_banned_words_absent(tasks):
    words = re.compile(rb"\b(sealed|score mode|falsenear|answer arm|version|pilot|experiment)\b", re.I)
    for env in tasks.glob("*/environment"):
        for path in env.rglob("*"):
            if path.is_file():
                assert not words.search(path.read_bytes()), path


def test_grader_ignores_checkcfg(tasks):
    for path in tasks.glob("*/tests/grade.py"):
        assert ".checkcfg" not in path.read_text()


def test_answer_dir_only_in_answer(tasks):
    for directory in tasks.iterdir():
        app = directory / "environment/app"
        assert (app / ".grader").exists() == directory.name.endswith("-answer")
        assert "def generate(" not in (app / ".check/task.py").read_text()
        if directory.name.endswith("-answer"):
            assert len(list((app / ".grader/hidden").glob("*.json"))) == 10
            assert len(list((app / ".grader/reference").glob("*.json"))) == 10


def test_edited_config_rejected(tasks, tmp_path):
    import shutil
    app = tmp_path / "app"
    shutil.copytree(tasks / "pack-score/environment/app", app)
    cfg = app / ".checkcfg.json"
    data = json.loads(cfg.read_text())
    data["visible_ref"]["v1"] += 1
    cfg.write_text(json.dumps(data))
    (app / "solve.py").touch()
    code = ("import sys; from pathlib import Path; a=Path(sys.argv[1]); sys.path.insert(0,str(a/'.check'));"
            "import check,task; sys.exit(check.main(task,a/'visible',a,a/'.checkcfg.json',verify_stamp=True))")
    result = subprocess.run([sys.executable, "-c", code, str(app)], capture_output=True, text=True)
    assert result.returncode == 2 and len(result.stdout.splitlines()) == 1 and not result.stderr
