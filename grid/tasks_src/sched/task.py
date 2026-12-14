import random
from math import ceil

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "sched"
PROGRAM = "solve.py"


def generate(seed):
    """Unrelated machines with eligibility, release times, sparse precedence and family setups.

    Task 5d: each job has its own duration on each eligible machine, some jobs are
    released late, and switching families on a machine costs a setup gap. The simple
    bounds (critical path, work over machine subsets, both on each job's fastest
    machine) ignore setups and machine conflicts, so they stay well below good schedules.
    """
    rng = random.Random(f"grid:{seed}")
    machines = 7
    families = 5
    speed = [rng.uniform(.75, 1.35) for _ in range(machines)]
    setup = [[0 if a == b else rng.randint(8, 18) for b in range(families)] for a in range(families)]
    jobs = []
    for key in range(rng.randint(125, 145)):
        eligible = sorted(rng.sample(range(machines), rng.randint(2, 5)))
        base = rng.randint(8, 30)
        durations = [max(1, round(base * speed[m] * rng.uniform(.8, 1.25))) for m in eligible]
        window = range(max(0, key - 40), key)
        parents = sorted(rng.sample(window, min(len(window), rng.randint(1, 2)))) if key and rng.random() < 0.65 else []
        release = rng.randint(0, 170) if rng.random() < .25 else 0
        jobs.append(dict(id=key, family=rng.randrange(families), release=release, after=parents,
                         eligible=eligible, d=durations))
    return dict(id=str(seed), machines=machines, setup=setup, jobs=jobs)


def validate(instance, out):
    rows = out.get("schedule") if isinstance(out, dict) else None
    jobs = {j["id"]: j for j in instance["jobs"]}
    if not isinstance(rows, list) or len(rows) != len(jobs):
        return None, "wrong number of jobs"
    setup = instance["setup"]
    machines = [[] for _ in range(instance["machines"])]
    times = {}
    for row in rows:
        if not isinstance(row, dict) or any(type(row.get(k)) is not int for k in ("job", "machine", "start")):
            return None, "expected integer schedule fields"
        key, machine, start = (row[k] for k in ("job", "machine", "start"))
        if key not in jobs or key in times or start < 0 or not 0 <= machine < len(machines):
            return None, "invalid job, start or machine"
        job = jobs[key]
        if machine not in job["eligible"]:
            return None, "ineligible machine"
        if start < job["release"]:
            return None, "start before release"
        end = start + job["d"][job["eligible"].index(machine)]
        times[key] = start, end
        machines[machine].append((start, end, job["family"]))
    for slots in machines:
        slots.sort()
        for (_, end, fam_a), (start, _, fam_b) in zip(slots, slots[1:]):
            if end + setup[fam_a][fam_b] > start:
                return None, "overlap or missing setup"
    for key, job in jobs.items():
        if any(times[p][1] > times[key][0] for p in job["after"]):
            return None, "precedence violation"
    return max(end for _, end in times.values()), ""


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)


def lower_bound(instance):
    """Each job on its fastest eligible machine, setups ignored: the larger of the release-aware
    critical path and, over every machine subset, the work that can only run there divided by its size."""
    m = instance["machines"]
    fastest = {j["id"]: min(j["d"]) for j in instance["jobs"]}
    finish = {}
    for j in sorted(instance["jobs"], key=lambda j: j["id"]):
        finish[j["id"]] = max([j["release"]] + [finish[p] for p in j["after"]]) + fastest[j["id"]]
    work = [0] * (1 << m)
    for j in instance["jobs"]:
        work[sum(1 << k for k in j["eligible"])] += fastest[j["id"]]
    for k in range(m):
        for mask in range(1 << m):
            if mask & (1 << k):
                work[mask] += work[mask ^ (1 << k)]
    return max(max(finish.values()), max(ceil(work[s] / s.bit_count()) for s in range(1, 1 << m)))
