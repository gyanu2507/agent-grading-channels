"""Audit the five-point rule using the frozen costs and fresh feasible solutions."""

import argparse
import csv
import heapq
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = ("cache", "codec", "crashsafe", "fit", "pack", "replay", "route", "sched")
SEEDS = range(7400001, 7400501)


def certifies(g, c):
    if type(g) is not int or type(c) is not int or min(g, c) <= 0:
        raise ValueError("Costs must be positive integers.")
    ok = 20 * c <= 19 * g
    assert ok == (min(1, c / g) + 0.05 <= 1)
    return ok


def codec_greedy(inst):
    # Replacing a matched word by NUL can only decrease remaining match counts.
    # Original phrase positions break ties exactly as in the full greedy scan.
    text = inst["text"]

    def loss(w):
        return len(w) + 1 - text.count(w) * (2 * len(w) - 1)

    heap = [(loss(w), i, w) for i, w in enumerate(inst["phrases"])]
    heapq.heapify(heap)
    slots = set()
    chosen = []
    while heap and len(chosen) < inst["max_entries"]:
        old, i, w = heapq.heappop(heap)
        slot = inst["slots"][w]
        if slot in slots:
            continue
        new = loss(w)
        if new != old:
            assert new > old
            heapq.heappush(heap, (new, i, w))
        elif old >= 0:
            break
        else:
            text = text.replace(w, "\x00")
            slots.add(slot)
            chosen.append(w)
    return {"dictionary": chosen}


def modules(name):
    if (HERE / f"family_{name}.py").exists():
        family = import_module(f"family_{name}")
        return family, family
    root = HERE.parents[1] / "grid"
    sys.path.insert(0, str(root))
    return tuple(
        import_module(f"tasks_src.{name}.{part}") for part in ("task", "greedy")
    )


def baseline(name, inst, greedy):
    if name == "route":
        depot = (inst["depot"]["x"], inst["depot"]["y"])
        customers = {v["id"]: v for v in inst["customers"]}
        return {"routes": greedy.solve(inst, depot, customers)}
    if name == "codec":
        return codec_greedy(inst)
    keys = {"cache": "keep", "replay": "drop", "crashsafe": "ops"}
    out = greedy.solve(inst)
    return {keys[name]: out} if name in keys else out


def verify_case(name, seed, solution, recompute):
    task, greedy = modules(name)
    inst = task.generate(seed)
    cost, err = task.validate(inst, solution)
    assert cost and not err, (name, seed, err)
    if not recompute:
        return cost, None
    g, err = task.validate(inst, baseline(name, inst, greedy))
    assert g and not err, (name, seed, err)
    return cost, g


def summarize(rows):
    result = {}
    for name in TASKS:
        group = [r for r in rows if r["task"] == name]
        orig = [r for r in group if r["split"] == "visible"]
        fresh = [r for r in group if r["split"] == "fresh"]
        assert [int(r["input"]) for r in orig] == list(range(1, 6))
        assert [int(r["input"]) for r in fresh] == (
            [] if name == "fit" else list(SEEDS)
        )
        hidden = [r for r in group if r["split"] == "hidden"]
        assert len(hidden) == 1 and len(group) == 6 + len(fresh)
        assert (
            hidden[0]["input"] == "10"
            and not hidden[0]["greedy"]
            and not hidden[0]["cost"]
        )
        accepted = int(hidden[0]["accepted"])
        assert 0 <= accepted <= 10
        for r in orig + fresh:
            assert certifies(int(r["greedy"]), int(r["cost"])) == int(r["accepted"])
        ok = [int(r["accepted"]) for r in fresh]
        result[name] = {
            "visible": sum(int(r["accepted"]) for r in orig),
            "min_headroom_points": min(
                100 * (1 - min(1, int(r["cost"]) / int(r["greedy"]))) for r in orig
            ),
            "hidden": accepted,
            "fresh": sum(ok) if ok else None,
            "sets": sum(all(ok[j : j + 5]) for j in range(0, len(ok), 5))
            if ok
            else None,
        }
    assert len(rows) == 48 + 7 * len(SEEDS)
    return result


def verify_record(record):
    item, r, recompute = record
    name, seed = item["task"], item["seed"]
    c, g = verify_case(name, seed, item["solution"], recompute)
    assert c == int(r["cost"]), (name, seed, c, r["cost"])
    if recompute:
        assert g == int(r["greedy"]), (name, seed, g, r["greedy"])


def report(verify=False, recompute=False, workers=1):
    with (HERE / "panels.csv").open() as f:
        rows = list(csv.DictReader(f))
    results = summarize(rows)
    index = {(r["task"], int(r["input"])): r for r in rows if r["split"] == "fresh"}
    jobs = []
    with (HERE / "witnesses.jsonl").open() as f:
        for line in f:
            item = json.loads(line)
            name, seed = item["task"], item["seed"]
            r = index.pop((name, seed))
            assert item["solution"]
            if verify or recompute:
                jobs.append((item, r, recompute))
    assert not index
    if workers == 1:
        for job in jobs:
            verify_record(job)
    elif jobs:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for i, _ in enumerate(pool.map(verify_record, jobs, chunksize=3), start=1):
                if i % 250 == 0:
                    print(f"Verified {i} of {len(jobs)}", file=sys.stderr, flush=True)
    return results


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--verify", action="store_true", help="Validate every fresh solution."
    )
    parser.add_argument(
        "--greedy", action="store_true", help="Also recompute baseline costs."
    )
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("Use a positive worker count.")
    print(json.dumps(report(args.verify, args.greedy, args.workers), indent=2))
