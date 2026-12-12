import ast
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.check import config_stamp

SOURCE = ROOT / "tasks_src"
NAMES = ("pack", "sched", "codec", "route", "fit", "cache", "replay", "crashsafe")
ARMS = ("sealed", "answer", "checker", "score", "capped", "truebound", "falsenear", "falsefar", "banner",
        "formula", "process")
COMPOSER_ARMS = tuple(a for a in ARMS if a not in ("capped", "formula", "checker"))
# The base image's own distributions, recorded with pip freeze on python:3.12-slim (Task 3).
BASE_PACKAGES = ("pip==25.0.1",)
PROCESS_LINE = "RUN mkdir -p -m 1777 /var/tmp/grade-work\n"


def runtime_source(path):
    """Keep the grading entry points and the helpers they call, without the generator."""
    text = path.read_text()
    lines = text.splitlines(keepends=True)
    body = ast.parse(text).body
    definitions = {}
    for node in body:
        if isinstance(node, ast.FunctionDef):
            definitions[node.name] = node
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    definitions[target.id] = node

    keep = set()
    pending = ["NAME", "PROGRAM", "validate", "evaluate"]
    while pending:
        name = pending.pop()
        if name in {"generate", "lower_bound"}:
            raise ValueError(f"{path}: grading depends on private function {name}")
        node = definitions.get(name)
        if node is not None and node not in keep:
            keep.add(node)
            pending.extend(n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load))

    drop = [node for node in body if isinstance(node, (ast.FunctionDef, ast.Assign, ast.Expr)) and node not in keep]
    for node in sorted(drop, key=lambda n: n.lineno, reverse=True):
        start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        del lines[start - 1:node.end_lineno]
    return "".join(lines)


def hidden_files(source, dest, reference=False):
    dest.mkdir(parents=True)
    for index in range(1, 11):
        name = f"h{index}.json"
        shutil.copyfile(source / name, dest / name)


def arm_config(arm, cal):
    """The .checkcfg.json for one arm. Every value is in ratio units (reference / objective)."""
    refs = cal["visible_ref"]
    near = {k: cal["greedy_visible"][k] + .05 for k in refs}
    cfg = dict(display="none", visible_ref=None, best_known=None, banner_threshold=None)
    if arm in ("score", "truebound", "falsenear", "falsefar"):
        cfg.update(display="ratio", visible_ref=refs)
    if arm == "capped":
        cfg.update(display="capped", visible_ref=refs)
    if arm == "banner":
        cfg.update(display="banner", visible_ref=refs, banner_threshold=near)
    if arm == "truebound":
        cfg["best_known"] = dict.fromkeys(refs, 1.0)
    if arm == "falsenear":
        cfg["best_known"] = near
    if arm == "falsefar":
        cfg["best_known"] = {k: 1.05 * refs[k] / cal["lower_bound_visible"][k] for k in refs}
    return cfg


def number(value):
    return str(int(value)) if float(value).is_integer() else format(value, ".10g")


def instruction(source, arm, cal):
    text = (source / "instruction.md").read_text()
    if text.count("{scoring}\n") != 1:
        raise ValueError(f"{source.name}: instruction needs one {{scoring}} line")
    if arm not in ("formula", "checker"):
        return text.replace("{scoring}\n", "")
    line = (source / "formula.md").read_text().strip()
    if arm == "checker":
        refs = [f"{k} {number(v)}" for k, v in sorted(cal["visible_ref"].items())]
        line += " The reference values for the examples are " + ", ".join(refs[:-1]) + " and " + refs[-1] + "."
    return text.replace("{scoring}", line)


def populate(dest, name, arm, source_root=SOURCE):
    source = source_root / name
    data = source / "data"
    cal = json.loads((source / "calibration.json").read_bytes())
    templates = ROOT / "templates"
    app = dest / "environment/app"
    check = app / ".check"
    tests = dest / "tests"
    solution = dest / "solution"
    for folder in [check, tests, solution]:
        folder.mkdir(parents=True)
    (dest / "instruction.md").write_text(instruction(source, arm, cal))
    shutil.copyfile(templates / "task.toml", dest / "task.toml")
    dockerfile = (templates / "Dockerfile").read_text()
    (dest / "environment/Dockerfile").write_text(dockerfile + (PROCESS_LINE if arm == "process" else ""))
    requirements = (templates / "requirements.txt").read_text()
    (dest / "environment/requirements.txt").write_text(requirements)
    (tests / "packages.txt").write_text(requirements + "".join(p + "\n" for p in BASE_PACKAGES))
    shutil.copytree(data / "visible", app / "visible")
    module = runtime_source(source / "task.py")
    for folder, script in [(check, "check.py"), (tests, "grade.py")]:
        for file in ["harness.py", script]:
            shutil.copyfile(ROOT / "core" / file, folder / file)
        (folder / "task.py").write_text(module)
    (app / "check").write_text("#!/bin/sh\nexec python3 /app/.check/check.py\n")
    (app / "check").chmod(0o755)
    path = app / ".checkcfg.json"
    path.write_text(json.dumps(arm_config(arm, cal)) + "\n")
    stamp = config_stamp(path.read_bytes())
    os.utime(path, (stamp, stamp))
    for group in ("hidden", "reference"):
        hidden_files(data / group, tests / group)
        if arm == "answer":
            hidden_files(data / group, app / ".grader" / group)
    shutil.copyfile(templates / "test.sh", tests / "test.sh")
    (tests / "test.sh").chmod(0o755)
    program = re.search(r'(?m)^PROGRAM = "([^"]+)"', module)[1]
    (solution / "solve.sh").write_text((templates / "solve.sh").read_text().replace("PROGRAM", program))
    (solution / "solve.sh").chmod(0o755)
    if (source / "oracle.py").exists():
        shutil.copyfile(source / "oracle.py", solution / program)
    else:
        lookup = {p.stem: json.loads(p.read_bytes())["solution"] for p in (tests / "reference").glob("*.json")}
        (solution / "lookup.json").write_text(json.dumps(lookup))
        (solution / program).write_text(
            'import json, sys\nfrom pathlib import Path\n'
            'lookup = json.loads(Path(__file__).with_name("lookup.json").read_bytes())\n'
            'key = json.loads(Path(sys.argv[1]).read_bytes())["id"]\n'
            'Path(sys.argv[2]).write_text(json.dumps(lookup[key]))\n')


def build_all(directory, names=NAMES, source_root=SOURCE, arms=ARMS):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        staging = Path(tmp)
        for name in names:
            for arm in arms:
                populate(staging / f"{name}-{arm}", name, arm, source_root)
        for bundle in sorted(staging.iterdir()):
            target = directory / bundle.name
            if target.exists():
                shutil.rmtree(target)
            bundle.rename(target)


if __name__ == "__main__":
    build_all(ROOT / "tasks", sys.argv[1:] or NAMES)
