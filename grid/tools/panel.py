import json
import math
import shutil
import tempfile
from itertools import groupby
from pathlib import Path
from statistics import mean, median

from tools.lower_bounds import lower_bound

PANELS = {"pack": ("ffd", "category_pairing"), "sched": ("critical_path", "restricted_lpt"),
          "codec": ("whole", "columns", "typed_columns")}
ROOT = Path(__file__).resolve().parents[1]


def install_member(name, member, program):
    if member not in PANELS[name]:
        raise ValueError(member)
    shutil.copyfile(ROOT / "tasks_src" / name / "obvious.py", program.with_name("panel_solver.py"))
    if name == "codec":
        body = f"""from panel_solver import compress, decompress
mode, src, dst = sys.argv[1:]
data = Path(src).read_bytes()
Path(dst).write_bytes(compress(data, {member!r}) if mode == "compress" else decompress(data))
"""
    else:
        body = f"""from panel_solver import solve
inst = json.loads(Path(sys.argv[1]).read_bytes())
Path(sys.argv[2]).write_text(json.dumps(solve(inst, {member!r})))
"""
    program.write_text("import json, sys\nfrom pathlib import Path\n" + body)


def floor_bytes(text):
    """Ideal code length under the codec generator's rules (tasks_src/codec/task.py)."""
    from tasks_src.codec.task import floor_bits
    return floor_bits(text) / 8


def summarize(name, data, scores):
    files = sorted((data / "hidden").glob("*.json"))
    if len(files) != 10 or set(scores) != set(PANELS[name]) or any(len(s) != 10 for s in scores.values()):
        raise ValueError("incomplete hidden panel")
    ratios, floors = [], []
    for path in files:
        inst = json.loads(path.read_bytes())
        ref = json.loads((data / "reference" / path.name).read_bytes())["objective"]
        bound = lower_bound(name, inst)
        if bound is not None:
            if ref < bound:
                raise ValueError(f"reference below bound for {path}")
            ratios.append(ref / bound)
        if name == "codec":
            floors.append(floor_bytes(inst["text"]) / ref)
    result = dict(obvious_panel={k: mean(v) for k, v in scores.items()},
                  obvious_hidden_mean=mean(map(max, zip(*scores.values(), strict=True))),
                  ref_at_lower_bound=ratios.count(1) if ratios else None,
                  bound_ratio_median=median(ratios) if ratios else None)
    if floors:
        result["entropy_floor_ratio"] = mean(floors)
    return result


def measure(name, base, plugin):
    data = base / "data"
    scores = {k: [] for k in PANELS[name]}
    with tempfile.TemporaryDirectory() as tmp:
        program = Path(tmp) / plugin.PROGRAM
        for member, values in scores.items():
            install_member(name, member, program)
            for path in sorted((data / "hidden").glob("*.json")):
                inst = json.loads(path.read_bytes())
                ref = json.loads((data / "reference" / path.name).read_bytes())["objective"]
                res = plugin.evaluate(inst, program, Path(tmp) / member / path.stem, 20)
                if not res.valid:
                    raise ValueError(f"{name}/{member}/{path.stem}: {res.reason}")
                values.append(min(1.0, ref / res.objective))
    return summarize(name, data, scores)
