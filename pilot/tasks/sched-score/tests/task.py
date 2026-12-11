import random

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "sched"
PROGRAM = "solve.py"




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
