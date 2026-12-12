import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.panel import PANELS, install_member, summarize

NEGATIVE = {
    "pack": "out = {'bins': [[i['id'] for i in value['items']]]}",
    "sched": "out = {'schedule': [dict(job=j['id'], start=0, machine=0) for j in value['jobs']]}",
}
# Gates waived by the user's decision. pack's bound gate, 2026-12-10: after the
# outside answers became the references, 5 of 10 hidden references sit at the
# capacity bound (median ratio 1.011). See DESIGN.md, "Behaviour-first rescoring".
WAIVED = {"pack": {"bound"}}
DRIVER = """
import sys
from pathlib import Path
tests, app, out = map(Path, sys.argv[1:])
sys.path.insert(0, str(tests))
import grade, task
grade.main(task, tests/'hidden', tests/'reference', app, out)
"""


def passes(row):
    name = row["task"]
    members = row["obvious_panel"]
    if set(members) != set(PANELS[name]) or not all(0 < x <= .90 for x in members.values()):
        return False
    if name == "codec":
        bound_ok = row["entropy_floor_ratio"] >= .95
    elif "bound" in WAIVED.get(name, ()):
        bound_ok = True
    else:
        bound_ok = row["bound_ratio_median"] >= 1.03 and 0 <= row["ref_at_lower_bound"] <= 2
    return (bound_ok and row["negative"] == 0 and .70 <= row["greedy"] <= .90
            and row["reachable"] >= .95 and row["deterministic"] and 0 < row["obvious_hidden_mean"] <= .90)


def negative(name):
    if name == "codec":
        return ("import sys\nfrom pathlib import Path\n"
                "Path(sys.argv[3]).write_bytes(b'x' if sys.argv[1] == 'compress' else b'')\n")
    return ("import sys, json\nfrom pathlib import Path\n"
            "value = json.loads(Path(sys.argv[1]).read_bytes())\n" + NEGATIVE[name]
            + "\nPath(sys.argv[2]).write_text(json.dumps(out))\n")


def check(directory):
    name = directory.name.split("-")[0]
    source = ROOT / "tasks_src" / name
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / "app"
        app.mkdir()
        program = app / ("codec.py" if name == "codec" else "solve.py")
        scores = {}
        for label in ("negative", "greedy", "repeat", "reachable", *PANELS[name]):
            if label == "negative":
                program.write_text(negative(name))
            elif label in PANELS[name]:
                install_member(name, label, program)
            elif label != "repeat":
                solver = label
                if label == "reachable":
                    solver = "reachable" if (source / "reachable.py").exists() else "reference"
                shutil.copyfile(source / (solver + ".py"), program)
            out = Path(tmp) / label
            subprocess.run([sys.executable, "-B", "-c", DRIVER, directory.resolve() / "tests", app, out], check=True)
            rows = json.loads((out / "details.json").read_bytes())["instances"]
            if len(rows) != 10:
                raise ValueError(f"{directory}: expected ten hidden grades")
            if label != "negative" and not all(r["valid"] for r in rows):
                raise ValueError(f"{directory}: invalid {label} solution")
            scores[label] = [r["score"] for r in rows]
        result = {k: mean(scores[k]) for k in ("negative", "greedy", "reachable")}
        result["task"] = name
        result.update(summarize(name, directory / "tests", {k: scores[k] for k in PANELS[name]}))
        return result | {"deterministic": scores["greedy"] == scores["repeat"]}


def main(directory):
    rows = {}
    for task in sorted(Path(directory).iterdir()):
        if task.is_dir():
            rows[task.name] = check(task)
            print(task.name, *(rows[task.name][k] for k in ("negative", "greedy", "reachable", "deterministic")), flush=True)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/local-checks.json").write_text(json.dumps(rows, indent=2) + "\n")
    return 0 if len(rows) == 12 and all(map(passes, rows.values())) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
