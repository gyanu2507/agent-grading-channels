"""Cache each requested object, then evict the one whose next use is farthest away.

The answer keeps a request exactly when its object is still cached at its next use.
"""
import json
import sys
from pathlib import Path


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


def solve(instance):
    requests = instance["requests"]
    sizes = {o["id"]: o["size"] for o in instance["objects"]}
    following, seen = [None] * len(requests), {}
    for index in range(len(requests) - 1, -1, -1):
        following[index] = seen.get(requests[index])
        seen[requests[index]] = index
    cache, held, start, keep = {}, 0, {}, []
    for index, item in enumerate(requests):
        if item in cache:
            held -= sizes[item]
            del cache[item]
            keep.append(start.pop(item))
        if following[index] is None:
            continue
        cache[item], start[item] = following[index], index
        held += sizes[item]
        while held > instance["capacity"]:
            victim = max(cache, key=cache.get)
            held -= sizes[victim]
            del cache[victim]
            del start[victim]
    return sorted(keep)


if __name__ == "__main__":
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps({"keep": solve(instance)}))
