"""Replace pack and sched references with better outside answers (DESIGN.md, 2026-12-10).

For each hidden and visible instance, every outside output in tools/outside/out is
validated with the task's own validate. The stored reference is replaced only when an
outside answer is strictly better. Prints one line per instance.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.build_refs import modules, save

OUT = ROOT / "tools/outside/out"


def adopt(task):
    plugin, _ = modules(task)
    data = ROOT / "tasks_src" / task / "data"
    changed = 0
    for split, keys in (("hidden", [f"h{i}" for i in range(1, 11)]), ("visible", [f"v{i}" for i in range(1, 6)])):
        for key in keys:
            inst = json.loads((data / split / f"{key}.json").read_bytes())
            path = data / "reference" / f"{key}.json"
            stored = json.loads(path.read_bytes())
            best = stored
            files = sorted(OUT.glob(f"{task}_{key}_s*.json"))
            if len(files) < 3:
                raise ValueError(f"{task}/{key}: expected 3 outside runs, found {len(files)}")
            for f in files:
                solution = json.loads(f.read_bytes())
                objective, reason = plugin.validate(inst, solution)
                if objective is None:
                    raise ValueError(f"{f.name}: {reason}")
                if objective < best["objective"]:
                    best = dict(objective=objective, solution=solution)
            if best is not stored:
                save(path, best)
                changed += 1
            print(task, key, stored["objective"], "->", best["objective"], flush=True)
    return changed


if __name__ == "__main__":
    for name in sys.argv[1:] or ["pack", "sched"]:
        print(name, "replaced", adopt(name))
