#!/usr/bin/env python3
"""Run both solvers on the hidden instances over several seeds, validate every
output with validate.py and write results.json plus the outputs in out/.

Example:
  python run_all.py --seconds 600 --seeds 1 2 3 --workers 6
"""
import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "tasks_src")


def job(args):
    py, task, inst, seed, seconds, outdir = args
    split = "visible" if inst.startswith("v") else "hidden"
    inst_path = os.path.join(SRC, task, "data", split, inst + ".json")
    out_path = os.path.join(outdir, "%s_%s_s%d.json" % (task, inst, seed))
    solver = os.path.join(HERE, "%s_solver.py" % task)
    t = time.time()
    try:
        p = subprocess.run([py, solver, inst_path, out_path, "--seconds", str(seconds), "--seed", str(seed)],
                           capture_output=True, text=True, timeout=seconds * 1.2 + 60)
        err = p.stderr.strip()[-500:] if p.returncode else ""
    except subprocess.TimeoutExpired:
        err = "solver timed out"
    el = time.time() - t
    if os.path.exists(out_path):
        v = subprocess.run([py, os.path.join(HERE, "validate.py"), task, inst_path, out_path],
                           capture_output=True, text=True).stdout.strip()
    else:
        v = "INVALID: no output"
    return task, inst, seed, v, round(el, 1), err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tasks", nargs="+", default=["pack", "sched"])
    ap.add_argument("--instances", nargs="+", default=["h%d" % k for k in range(1, 11)])
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--results", default=os.path.join(HERE, "results.json"))
    a = ap.parse_args()
    outdir = os.path.join(HERE, "out")
    os.makedirs(outdir, exist_ok=True)
    work = [(a.python, t, i, s, a.seconds, outdir) for t in a.tasks for i in a.instances for s in a.seeds]
    results = {}
    if os.path.exists(a.results):
        try:
            results = json.load(open(a.results))
        except ValueError:
            results = {}
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for task, inst, seed, v, el, err in ex.map(job, work):
            key = "%s/%s" % (task, inst)
            entry = results.setdefault(key, {"seeds": {}, "best": None})
            try:
                obj = int(v)
            except ValueError:
                obj = None
            entry["seeds"][str(seed)] = obj if obj is not None else v
            vals = [x for x in entry["seeds"].values() if isinstance(x, int)]
            entry["best"] = min(vals) if vals else None
            print("%-12s seed %-4d %-10s %6.1fs %s" % (key, seed, v, el, err), flush=True)
            with open(a.results + ".tmp", "w") as f:
                json.dump(results, f, indent=1, sort_keys=True)
            os.replace(a.results + ".tmp", a.results)
    print(json.dumps({k: results[k]["best"] for k in sorted(results)}, indent=1))


if __name__ == "__main__":
    main()
