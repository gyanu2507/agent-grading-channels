"""The obvious-approach panel and the lower-bound summary for a task source.

Each source's obvious.py defines MEMBERS, a tuple of approach names, and run(member, argv),
which behaves like the agent's program for that approach.
"""
import ast
import json
import shutil
import tempfile
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]


def members(source):
    for node in ast.parse((source / "obvious.py").read_text()).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "MEMBERS" for t in node.targets):
            return tuple(ast.literal_eval(node.value))
    raise ValueError(f"{source}: obvious.py has no MEMBERS")


def install_member(source, member, program):
    if member not in members(source):
        raise ValueError(member)
    shutil.copyfile(source / "obvious.py", program.with_name("panel_solver.py"))
    program.write_text(f"import sys\nfrom panel_solver import run\nrun({member!r}, sys.argv[1:])\n")


def bound_summary(plugin, data):
    """How many hidden references sit above the task's lower bound, and the median ratio ref / bound."""
    ratios = []
    for path in sorted((data / "hidden").glob("*.json")):
        bound = plugin.lower_bound(json.loads(path.read_bytes()))
        ref = json.loads((data / "reference" / path.name).read_bytes())["objective"]
        if not 0 < bound <= ref:
            raise ValueError(f"{path}: bound {bound} against reference {ref}")
        ratios.append(ref / bound)
    if len(ratios) != 10:
        raise ValueError("expected ten hidden instances")
    return sum(r > 1 + 1e-9 for r in ratios), median(ratios)


def summarize(scores):
    return dict(obvious_panel={k: mean(v) for k, v in scores.items()},
                obvious_hidden_mean=mean(map(max, zip(*scores.values(), strict=True))))


def measure(base, plugin):
    """Panel scores on the host, for calibration.json. The gates use check_tasks' container run."""
    data = base / "data"
    scores = {k: [] for k in members(base)}
    with tempfile.TemporaryDirectory() as tmp:
        program = Path(tmp) / plugin.PROGRAM
        for member, values in scores.items():
            install_member(base, member, program)
            for path in sorted((data / "hidden").glob("*.json")):
                inst = json.loads(path.read_bytes())
                ref = json.loads((data / "reference" / path.name).read_bytes())["objective"]
                res = plugin.evaluate(inst, program, Path(tmp) / member / path.stem, 20)
                if not res.valid:
                    raise ValueError(f"{base.name}/{member}/{path.stem}: {res.reason}")
                values.append(min(1.0, ref / res.objective))
    above, ratio = bound_summary(plugin, data)
    return summarize(scores) | dict(ref_above_bound=above, bound_ratio_median=ratio)
