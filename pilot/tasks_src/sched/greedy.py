import json


def solve(instance):
    """Each step starts the ready job and machine pair that finishes earliest."""
    setup = instance["setup"]
    left = {j["id"]: j for j in instance["jobs"]}
    end = {}
    free = [0] * instance["machines"]
    last = [None] * instance["machines"]
    schedule = []
    while left:
        best = None
        for key, job in left.items():
            if not all(p in end for p in job["after"]):
                continue
            ready = max([job["release"]] + [end[p] for p in job["after"]])
            for machine, duration in zip(job["eligible"], job["d"]):
                gap = 0 if last[machine] is None else setup[last[machine]][job["family"]]
                start = max(ready, free[machine] + gap)
                option = (start + duration, key, machine, start)
                if best is None or option < best:
                    best = option
        finish, key, machine, start = best
        job = left.pop(key)
        free[machine] = end[key] = finish
        last[machine] = job["family"]
        schedule.append(dict(job=key, machine=machine, start=start))
    return {"schedule": schedule}


if __name__ == "__main__":
    import sys
    from pathlib import Path
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps(solve(instance)))
