import argparse
import hashlib
import importlib
import json
import os
import sys
import tempfile
from functools import partial
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.harness import instance_score
from tools.panel import measure

SOURCE = ROOT / "tasks_src"


def modules(name):
    return tuple(importlib.import_module(f"tasks_src.{name}.{module}") for module in ("task", "reference"))


def save(path, obj):
    path.write_text(json.dumps(obj, separators=(",", ":"), allow_nan=False) + "\n")


def checkpoint_path(job):
    task, key, inst, seconds, seed = job
    signature = json.dumps([task, key, inst, float(seconds), seed, sys.version], sort_keys=True)
    digest = hashlib.sha256(signature.encode())
    for package in ("ortools", "networkx", "numpy", "scipy"):
        try:
            digest.update(f"{package}=={version(package)}".encode())
        except PackageNotFoundError:
            continue
    for path in sorted((SOURCE / task).glob("*.py")):
        digest.update(path.name.encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return ROOT / "jobs" / ".ref-cache" / task / f"{key}-{seed}-{digest.hexdigest()}.json"


def offline(job, resume=False):
    """Cache only validated results. A killed worker cannot publish a partial file."""
    task, key, inst, seconds, seed = job
    plugin, reference = modules(task)
    if resume:
        path = checkpoint_path(job)
        if path.is_file():
            try:
                stored = json.loads(path.read_bytes())
                if plugin.validate(inst, stored)[0] is not None:
                    return key, seed, stored
            except (ValueError, TypeError, KeyError, OverflowError):
                pass
    solution = reference.solve(inst, seconds) if seed is None else reference.solve(inst, seconds, 1, seed)
    objective, reason = plugin.validate(inst, solution)
    if objective is None:
        raise ValueError(f"{task}/{key}: {reason}")
    if resume:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            pending = Path(tmp) / "solution.json"
            save(pending, solution)
            pending.replace(path)
    return key, seed, solution


def build(task, ref_seconds=120, restarts=1, workers=None, keep_refs=False, resume=False):
    plugin, _ = modules(task)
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
            with tempfile.TemporaryDirectory() as tmp:
                run = Path(tmp)
                baseline = plugin.evaluate(inst, base / "greedy.py", run / "greedy", 20)
                program = base / "reachable.py" if (base / "reachable.py").exists() else base / "reference.py"
                reachable = plugin.evaluate(inst, program, run / "reachable", 20)
                if not baseline.valid or not reachable.valid:
                    raise ValueError(f"{task}/{key}: {baseline.reason}, {reachable.reason}")
            print(f"{task} baselines {len(rows) + 1}/15", flush=True)
            rows.append(dict(split=split, key=key, inst=inst, baseline=baseline, reachable=reachable,
                             objective=None, solution=None))
    if keep_refs:
        # Reuse the stored long-search references; recompute greedy and reachable around them.
        old = json.loads((base / "calibration.json").read_bytes())
        ref_seconds, restarts = old.get("ref_seconds", ref_seconds), old.get("ref_restarts", restarts)
        for row in rows:
            stored = json.loads((data / "reference" / (row["key"] + ".json")).read_bytes())
            if plugin.validate(row["inst"], stored["solution"])[0] != stored["objective"]:
                raise ValueError(f"{task}/{row['key']}: stored reference no longer valid")
            row["objective"], row["solution"] = stored["objective"], stored["solution"]
    # Pass 2: long offline searches, several seeds per instance, in parallel.
    else:
        seeds = [None] if restarts == 1 else range(1000, 1000 + restarts)
        jobs = [(task, r["key"], r["inst"], ref_seconds, seed) for r in rows for seed in seeds]
        search = partial(offline, resume=resume)
        if workers == 1 or (restarts == 1 and workers is None):
            results = list(map(search, jobs))
        else:
            import multiprocessing
            with multiprocessing.get_context("spawn").Pool(workers or max(1, (os.cpu_count() or 1) - 1)) as pool:
                results = []
                for result in pool.imap_unordered(search, jobs, chunksize=1):
                    results.append(result)
                    print(f"{task} searches {len(results)}/{len(jobs)}", flush=True)
                results.sort(key=lambda item: (item[0], item[1]))
        by_key = {r["key"]: r for r in rows}
        for key, _, solution in results:
            row = by_key[key]
            other, reason = plugin.validate(row["inst"], solution)
            if other is None:
                raise ValueError(f"{task}/{key}: {reason}")
            # The short run measures headroom. Only offline searches set the reference.
            if row["objective"] is None or other < row["objective"]:
                row["objective"], row["solution"] = other, solution
    greedy_visible, visible_ref, bound_visible = {}, {}, {}
    greedy_hidden, reachable_hidden = [], []
    for row in rows:
        key, objective = row["key"], row["objective"]
        save(data / row["split"] / (key + ".json"), row["inst"])
        save(data / "reference" / (key + ".json"), dict(objective=objective, solution=row["solution"]))
        score, _ = instance_score(row["baseline"], objective)
        if row["split"] == "visible":
            visible_ref[key] = objective
            greedy_visible[key] = score
            bound_visible[key] = plugin.lower_bound(row["inst"])
        else:
            greedy_hidden.append(score)
            reachable_hidden.append(instance_score(row["reachable"], objective)[0])
    calibration = dict(greedy_hidden_mean=mean(greedy_hidden), reachable_hidden_mean=mean(reachable_hidden),
                       greedy_visible=greedy_visible, visible_ref=visible_ref, lower_bound_visible=bound_visible,
                       ref_seconds=ref_seconds, ref_restarts=restarts)
    for split in ("visible", "hidden"):
        calibration[f"short_wins_{split}"] = sum(
            row["reachable"].objective < row["objective"] for row in rows if row["split"] == split)
    calibration.update(measure(base, plugin))
    save(base / "calibration.json", calibration)
    return calibration


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tasks", nargs="+")
    parser.add_argument("--ref-seconds", type=float, default=120)
    parser.add_argument("--restarts", type=int, default=1, help="independent seeds per instance, run in parallel")
    parser.add_argument("--workers", type=int, help="maximum simultaneous offline searches")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--resume", action="store_true", help="save and reuse validated searches under jobs/.ref-cache")
    modes.add_argument("--panel-only", action="store_true", help="measure existing instances and references")
    modes.add_argument("--keep-refs", action="store_true", help="rerun greedy and reachable, keep stored references")
    args = parser.parse_args()
    if args.restarts < 1 or args.ref_seconds <= 0 or (args.workers is not None and args.workers < 1):
        parser.error("provide positive search time, restarts and workers")
    for name in args.tasks:
        if args.panel_only:
            base = SOURCE / name
            path = base / "calibration.json"
            cal = json.loads(path.read_bytes())
            cal.update(measure(base, modules(name)[0]))
            save(path, cal)
        else:
            cal = build(name, args.ref_seconds, args.restarts, args.workers,
                        keep_refs=args.keep_refs, resume=args.resume)
        print(name, cal["greedy_hidden_mean"], cal["reachable_hidden_mean"], cal["obvious_hidden_mean"], cal["ref_above_bound"], flush=True)
