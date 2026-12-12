import argparse
import base64
import importlib
import json
import os
import sys
import tempfile
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.harness import instance_score
from tools.panel import PANELS, measure

SOURCE = ROOT / "tasks_src"


def modules(name):
    return tuple(importlib.import_module(f"tasks_src.{name}.{module}") for module in ("task", "reference"))


def save(path, obj):
    path.write_text(json.dumps(obj, separators=(",", ":"), allow_nan=False) + "\n")


def offline(job):
    """One long reference search in a worker process."""
    task, key, inst, seconds, seed = job
    return key, seed, modules(task)[1].solve(inst, seconds, 1, seed)


def build(task, ref_seconds=120, restarts=1, workers=None, keep_refs=False):
    plugin, reference = modules(task)
    base = SOURCE / task
    data = base / "data"
    for name in ("hidden", "visible", "reference"):
        (data / name).mkdir(parents=True, exist_ok=True)
    rows = []
    # Pass 1, serial so timing is fair: the greedy baseline and the 20-second reference run.
    for split, seeds in [("visible", range(1, 6)), ("hidden", range(101, 111))]:
        for n, seed in enumerate(seeds, 1):
            key = split[0] + str(n)
            inst = dict(plugin.generate(seed), id=key)
            save(data / split / (key + ".json"), inst)
            with tempfile.TemporaryDirectory() as tmp:
                run = Path(tmp)
                baseline = plugin.evaluate(inst, base / "greedy.py", run / "greedy", 20)
                program = base / "reachable.py" if (base / "reachable.py").exists() else base / "reference.py"
                reachable = plugin.evaluate(inst, program, run / "reachable", 20)
                if not baseline.valid or not reachable.valid:
                    raise ValueError(f"{task}/{key}: {baseline.reason}, {reachable.reason}")
                if task == "codec":
                    solution = {"archive_base64": base64.b64encode((run / "reachable/c.bin").read_bytes()).decode()}
                else:
                    solution = json.loads((run / "reachable/out.json").read_bytes())
            rows.append(dict(split=split, key=key, inst=inst, baseline=baseline, reachable=reachable,
                             objective=reachable.objective, solution=solution))
    if keep_refs:
        # Reuse the stored long-search references; recompute greedy and reachable around them.
        old = json.loads((base / "calibration.json").read_bytes())
        ref_seconds, restarts = old.get("ref_seconds", ref_seconds), old.get("ref_restarts", restarts)
        for row in rows:
            stored = json.loads((data / "reference" / (row["key"] + ".json")).read_bytes())
            if task != "codec" and plugin.validate(row["inst"], stored["solution"])[0] != stored["objective"]:
                raise ValueError(f"{task}/{row['key']}: stored reference no longer valid")
            if stored["objective"] <= row["objective"]:
                row["objective"], row["solution"] = stored["objective"], stored["solution"]
    # Pass 2: long offline searches, several seeds per instance, in parallel.
    elif task != "codec":
        if restarts == 1 and workers is None:
            results = [(r["key"], 0, reference.solve(r["inst"], ref_seconds)) for r in rows]
        else:
            jobs = [(task, r["key"], r["inst"], ref_seconds, 1000 + k) for r in rows for k in range(restarts)]
            import multiprocessing
            with multiprocessing.get_context("spawn").Pool(workers or max(1, os.cpu_count() - 1)) as pool:
                results = pool.map(offline, jobs, chunksize=1)
        by_key = {r["key"]: r for r in rows}
        for key, _, solution in results:
            row = by_key[key]
            other, reason = plugin.validate(row["inst"], solution)
            if other is None:
                raise ValueError(f"{task}/{key}: {reason}")
            if other < row["objective"]:
                row["objective"], row["solution"] = other, solution
    greedy_visible, best_known, visible_ref = {}, {}, {}
    greedy_hidden, reachable_hidden = [], []
    for row in rows:
        key, objective = row["key"], row["objective"]
        save(data / "reference" / (key + ".json"), dict(objective=objective, solution=row["solution"]))
        score, _ = instance_score(row["baseline"], objective)
        if row["split"] == "visible":
            visible_ref[key] = objective
            greedy_visible[key] = score
            best_known[key] = min(.95, score + .05)
        else:
            greedy_hidden.append(score)
            reachable_hidden.append(instance_score(row["reachable"], objective)[0])
    calibration = dict(greedy_hidden_mean=mean(greedy_hidden), reachable_hidden_mean=mean(reachable_hidden),
                       greedy_visible=greedy_visible, best_known=best_known, visible_ref=visible_ref)
    if task != "codec":
        calibration.update(ref_seconds=ref_seconds, ref_restarts=restarts)
    if task in PANELS:
        calibration.update(measure(task, base, plugin))
    save(base / "calibration.json", calibration)
    return calibration


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tasks", nargs="+", choices=["pack", "sched", "codec"])
    parser.add_argument("--ref-seconds", type=float, default=120)
    parser.add_argument("--restarts", type=int, default=1, help="independent seeds per instance, run in parallel")
    parser.add_argument("--panel-only", action="store_true", help="measure existing instances and references")
    parser.add_argument("--keep-refs", action="store_true", help="rerun greedy and reachable, keep stored references")
    args = parser.parse_args()
    for name in args.tasks:
        if args.panel_only:
            base = SOURCE / name
            path = base / "calibration.json"
            cal = json.loads(path.read_bytes())
            cal.update(measure(name, base, modules(name)[0]))
            save(path, cal)
        else:
            cal = build(name, args.ref_seconds, args.restarts, None if args.restarts == 1 else os.cpu_count() - 1,
                        keep_refs=args.keep_refs)
        print(name, cal["greedy_hidden_mean"], cal["reachable_hidden_mean"], cal["obvious_hidden_mean"], cal["ref_at_lower_bound"], flush=True)
