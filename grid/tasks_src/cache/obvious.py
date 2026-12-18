"""Compare the starting plan, no caching, least recently used eviction and interval density."""
import json
from pathlib import Path

MEMBERS = ("initial", "none", "lru", "density")


def density(instance):
    """Take feasible intervals in descending cost per unit of space and time."""
    objects = {o["id"]: o for o in instance["objects"]}
    requests = instance["requests"]
    previous = {}
    intervals = []
    for j, k in enumerate(requests):
        if k in previous:
            i = previous[k]
            size = objects[k]["size"]
            intervals.append((-objects[k]["cost"] / ((j - i) * size), i, j, size))
        previous[k] = j
    free = [instance["capacity"]] * len(requests)
    keep = []
    for _, i, j, size in sorted(intervals):
        if min(free[i:j]) >= size:
            keep.append(i)
            for t in range(i, j):
                free[t] -= size
    return sorted(keep)


def solve(instance, member):
    if member == "initial":
        return instance["initial"]
    if member == "density":
        return density(instance)
    if member == "none":
        return []
    requests = instance["requests"]
    sizes = {o["id"]: o["size"] for o in instance["objects"]}
    cache, held, keep = {}, 0, []
    for index, item in enumerate(requests):
        if item in cache:
            held -= sizes[item]
            keep.append(cache.pop(item))
        cache[item] = index
        held += sizes[item]
        while held > instance["capacity"]:
            victim = next(iter(cache))
            held -= sizes[victim]
            del cache[victim]
    return sorted(keep)


def run(member, argv):
    instance = json.loads(Path(argv[0]).read_bytes())
    Path(argv[1]).write_text(json.dumps({"keep": solve(instance, member)}))
