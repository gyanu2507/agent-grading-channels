import json
import sys
from functools import cache
from pathlib import Path


def dispatch(instance, rule):
    """List scheduling: the best-priority ready job goes where it finishes earliest."""
    jobs = {j["id"]: j for j in instance["jobs"]}
    setup = instance["setup"]
    successors = {key: [] for key in jobs}
    for key, job in jobs.items():
        for parent in job["after"]:
            successors[parent].append(key)

    @cache
    def tail(key):
        return min(jobs[key]["d"]) + max(map(tail, successors[key]), default=0)

    if rule == "restricted_lpt":
        priority = lambda key: (len(jobs[key]["eligible"]), -min(jobs[key]["d"]), key)
    else:
        priority = lambda key: (-tail(key), key)
    left = sorted(jobs, key=priority)
    free = [0] * instance["machines"]
    last = [None] * instance["machines"]
    finish = {}
    rows = []
    while left:
        rank, key = next((i, k) for i, k in enumerate(left) if all(p in finish for p in jobs[k]["after"]))
        job = jobs[key]
        ready = max([job["release"]] + [finish[p] for p in job["after"]])
        options = []
        for machine, duration in zip(job["eligible"], job["d"]):
            gap = 0 if last[machine] is None else setup[last[machine]][job["family"]]
            start = max(ready, free[machine] + gap)
            options.append((start + duration, machine, start))
        end, machine, start = min(options)
        left.pop(rank)
        finish[key] = free[machine] = end
        last[machine] = job["family"]
        rows.append(dict(job=key, machine=machine, start=start))
    return {"schedule": rows}


MEMBERS = PANEL = ("critical_path", "restricted_lpt")


def solve(instance, rule=None):
    rules = [rule] if rule else list(PANEL)
    def makespan(sol):
        jobs = {j["id"]: j for j in instance["jobs"]}
        return max(r["start"] + jobs[r["job"]]["d"][jobs[r["job"]]["eligible"].index(r["machine"])]
                   for r in sol["schedule"])
    return min((dispatch(instance, r) for r in rules), key=makespan)


def run(member, argv):
    instance = json.loads(Path(argv[0]).read_bytes())
    Path(argv[1]).write_text(json.dumps(solve(instance, member)))


if __name__ == "__main__":
    run(None, sys.argv[1:])
