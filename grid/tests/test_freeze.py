import json

from tools import freeze


def tree(root):
    (root / "tasks_src/a/data/hidden").mkdir(parents=True)
    (root / "tasks_src/a/data/hidden/h1.json").write_text("{}")
    (root / "tasks_src/a/task.py").write_text("x = 1\n")
    (root / "core").mkdir()
    (root / "core/grade.py").write_text("y = 2\n")
    (root / "reports").mkdir()
    (root / "reports/gates-a.json").write_text(json.dumps(dict(task="a", passed=True, failed=[], greedy=.8)))
    return root


def test_hashes_cover_hidden_data(tmp_path):
    hashes = freeze.hashes(tree(tmp_path), ["tasks_src", "core"])
    assert "tasks_src/a/data/hidden/h1.json" in hashes and "core/grade.py" in hashes
    assert all(len(v) == 64 for v in hashes.values())


def test_change_is_detected(tmp_path):
    root = tree(tmp_path)
    before = freeze.hashes(root, ["tasks_src"])
    (root / "tasks_src/a/task.py").write_text("x = 2\n")
    assert freeze.changed(before, freeze.hashes(root, ["tasks_src"])) == ["tasks_src/a/task.py"]


def test_report_lists_gates_and_hashes(tmp_path):
    root = tree(tmp_path)
    text = freeze.report(root, ["tasks_src", "core"], "2026-12-13")
    assert "| a | passed |" in text and "tasks_src/a/data/hidden/h1.json" in text and "2026-12-13" in text


def test_pycache_ignored(tmp_path):
    root = tree(tmp_path)
    (root / "core/__pycache__").mkdir()
    (root / "core/__pycache__/grade.pyc").write_bytes(b"x")
    assert not any("__pycache__" in k for k in freeze.hashes(root, ["core"]))
