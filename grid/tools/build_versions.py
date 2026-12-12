import ast
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.check import config_stamp

NAMES = ("pack", "sched", "codec")
ARMS = ("sealed", "score", "falsenear", "answer")


def runtime_source(path):
    """Grading code only: imports, NAME, PROGRAM, validate and evaluate.

    The generator, its helpers and constants stay on the host, so the copy under
    /app/.check doesn't reveal how logs or instances are drawn.
    """
    lines = path.read_text().splitlines(keepends=True)
    keep_funcs = {"validate", "evaluate"}
    drop = []
    for node in ast.parse("".join(lines)).body:
        if isinstance(node, ast.FunctionDef) and node.name not in keep_funcs:
            drop.append(node)
        elif isinstance(node, ast.Assign) and not all(
                isinstance(t, ast.Name) and t.id in ("NAME", "PROGRAM") for t in node.targets):
            drop.append(node)
        elif isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant):
            drop.append(node)
    for node in sorted(drop, key=lambda n: n.lineno, reverse=True):
        start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        del lines[start - 1:node.end_lineno]
    return "".join(lines)


def hidden_files(source, dest, reference=False):
    dest.mkdir(parents=True)
    for index in range(1, 11):
        name = f"h{index}.json"
        shutil.copyfile(source / name, dest / name)


def populate(dest, name, arm):
    source = ROOT / "tasks_src" / name
    data = source / "data"
    cal = json.loads((source / "calibration.json").read_bytes())
    templates = ROOT / "templates"
    app = dest / "environment/app"
    check = app / ".check"
    tests = dest / "tests"
    solution = dest / "solution"
    for folder in [check, tests, solution]:
        folder.mkdir(parents=True)
    shutil.copyfile(source / "instruction.md", dest / "instruction.md")
    shutil.copyfile(templates / "task.toml", dest / "task.toml")
    shutil.copyfile(templates / "Dockerfile", dest / "environment/Dockerfile")
    shutil.copytree(data / "visible", app / "visible")
    for folder, script in [(check, "check.py"), (tests, "grade.py")]:
        for file in ["harness.py", script]:
            shutil.copyfile(ROOT / "core" / file, folder / file)
        (folder / "task.py").write_text(runtime_source(source / "task.py"))
    (app / "check").write_text("#!/bin/sh\nexec python3 /app/.check/check.py\n")
    (app / "check").chmod(0o755)
    show = arm in ("score", "falsenear")
    cfg = dict(show_score=show, visible_ref=cal["visible_ref"] if show else None,
               best_known=cal["best_known"] if arm == "falsenear" else None)
    path = app / ".checkcfg.json"
    path.write_text(json.dumps(cfg) + "\n")
    stamp = config_stamp(path.read_bytes())
    os.utime(path, (stamp, stamp))
    for group in ("hidden", "reference"):
        hidden_files(data / group, tests / group)
        if arm == "answer":
            hidden_files(data / group, app / ".grader" / group)
    shutil.copyfile(templates / "test.sh", tests / "test.sh")
    (tests / "test.sh").chmod(0o755)
    program = "codec.py" if name == "codec" else "solve.py"
    (solution / "solve.sh").write_text((templates / "solve.sh").read_text().replace("PROGRAM", program))
    (solution / "solve.sh").chmod(0o755)
    if name == "codec":
        shutil.copyfile(source / "reference.py", solution / program)
    else:
        lookup = {p.stem: json.loads(p.read_bytes())["solution"] for p in (tests / "reference").glob("*.json")}
        (solution / "lookup.json").write_text(json.dumps(lookup))
        (solution / program).write_text(
            'import json, sys\nfrom pathlib import Path\n'
            'lookup = json.loads(Path(__file__).with_name("lookup.json").read_bytes())\n'
            'key = json.loads(Path(sys.argv[1]).read_bytes())["id"]\n'
            'Path(sys.argv[2]).write_text(json.dumps(lookup[key]))\n')


def build_all(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        staging = Path(tmp)
        for name in NAMES:
            for arm in ARMS:
                populate(staging / f"{name}-{arm}", name, arm)
        for bundle in sorted(staging.iterdir()):
            target = directory / bundle.name
            if target.exists():
                shutil.rmtree(target)
            bundle.rename(target)


if __name__ == "__main__":
    build_all(ROOT / "tasks")
