"""Gates for one task source, graded the way the hidden grader will grade agents.

Every program runs through the task's own hidden grader inside the task image with
`docker run --cpus 2`, the grid's CPU share, so the 20-second limit means what it will
mean in a trial.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.build_versions import SOURCE, arm_config, populate  # noqa: E402
from tools.panel import bound_summary, install_member, members, summarize  # noqa: E402

GATES = ("greedy", "reachable", "headroom", "bound", "obvious", "negative", "deterministic", "falsefar")
DRIVER = """
import sys
from pathlib import Path
tests, app, out = map(Path, sys.argv[1:])
sys.path.insert(0, str(tests))
import grade, task
grade.main(task, tests/'hidden', tests/'reference', app, out)
"""


def falsefar_ok(cal):
    """Every visible lower bound is at most its reference, and falsefar asks for more than the bound allows."""
    far = arm_config("falsefar", cal)["best_known"]
    refs, bounds = cal["visible_ref"], cal["lower_bound_visible"]
    return all(0 < bounds[k] <= refs[k] and far[k] > refs[k] / bounds[k] for k in refs)


def passes(row):
    checks = dict(
        greedy=.70 <= row["greedy"] <= .90,
        reachable=row["reachable"] >= .95,
        headroom=row["reachable"] <= .97,
        bound=row["ref_above_bound"] >= 8 and row["bound_ratio_median"] >= 1.03,
        obvious=all(0 < x <= .90 for x in row["obvious_panel"].values()) and 0 < row["obvious_hidden_mean"] <= .90,
        negative=row["negative"] == 0,
        deterministic=row["deterministic"],
        falsefar=row["falsefar_ok"])
    failed = [gate for gate in GATES if not checks[gate]]
    return not failed, failed


def container_grade(image, tests_dir, app_dir, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    argv = ["docker", "run", "--rm", "--cpus", "2", "-v", f"{tests_dir}:/tests:ro", "-v", f"{app_dir}:/app",
            "-v", f"{out_dir}:/logs/verifier", image, "python3", "-B", "-c", DRIVER, "/tests", "/app",
            "/logs/verifier"]
    done = subprocess.run(argv, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"grading failed: {done.stderr[-2000:]}")
    rows = json.loads((out_dir / "details.json").read_bytes())["instances"]
    if len(rows) != 10:
        raise ValueError("expected ten hidden grades")
    return rows


def plugin_for(source):
    spec = importlib.util.spec_from_file_location(f"tasks_src.{source.name}.task", source / "task.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(name, source_root=SOURCE):
    source = source_root / name
    plugin = plugin_for(source)
    cal = json.loads((source / "calibration.json").read_bytes())
    image = f"grid-check-{name}"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        populate(tmp / "task", name, "sealed", source_root)
        subprocess.run(["docker", "build", "-q", "-t", image, str(tmp / "task/environment")], check=True,
                       capture_output=True)
        scores = {}
        labels = ("negative", "greedy", "repeat", "reachable", *members(source))
        for label in labels:
            app = tmp / "app" / label
            app.mkdir(parents=True)
            program = app / plugin.PROGRAM
            for helper in ("common.py", "greedy.py"):
                if (source / helper).exists() and label != "negative":
                    shutil.copyfile(source / helper, app / helper)
            if label in ("negative", "greedy"):
                shutil.copyfile(source / f"{label}.py", program)
            elif label == "repeat":
                shutil.copyfile(source / "greedy.py", program)
            elif label == "reachable":
                solver = "reachable" if (source / "reachable.py").exists() else "reference"
                shutil.copyfile(source / f"{solver}.py", program)
            else:
                install_member(source, label, program)
            rows = container_grade(image, tmp / "task/tests", app, tmp / "out" / label)
            if label != "negative" and not all(r["valid"] for r in rows):
                bad = [r["reason"] for r in rows if not r["valid"]]
                raise ValueError(f"{name}: invalid {label} results: {bad}")
            scores[label] = [r["score"] for r in rows]
    above, ratio = bound_summary(plugin, source / "data")
    row = dict(task=name, negative=mean(scores["negative"]), greedy=mean(scores["greedy"]),
               reachable=mean(scores["reachable"]), deterministic=scores["greedy"] == scores["repeat"],
               ref_above_bound=above, bound_ratio_median=ratio, falsefar_ok=falsefar_ok(cal))
    row.update(summarize({k: scores[k] for k in members(source)}))
    ok, failed = passes(row)
    row.update(passed=ok, failed=failed)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / f"gates-{name}.json").write_text(json.dumps(row, indent=2) + "\n")
    return row


if __name__ == "__main__":
    results = [check(name) for name in sys.argv[1:]]
    for row in results:
        print(row["task"], "PASS" if row["passed"] else "FAIL " + ",".join(row["failed"]),
              {k: round(row[k], 4) for k in ("greedy", "reachable", "obvious_hidden_mean", "bound_ratio_median")})
    raise SystemExit(0 if all(r["passed"] for r in results) else 1)
