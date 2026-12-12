from collections import defaultdict
from graphlib import TopologicalSorter
from math import ceil


def lower_bound(name, instance):
    if name == "pack":
        cats = defaultdict(lambda: [0, 0])
        for item in instance["items"]:
            total = cats[item["cat"]]
            total[0] += item["w"]
            total[1] += item["v"]
        wc, vc = instance["weight_cap"], instance["volume_cap"]
        incidences = sum(max(ceil(w / wc), ceil(v / vc)) for w, v in cats.values())
        return max(ceil(sum(w for w, _ in cats.values()) / wc),
                   ceil(sum(v for _, v in cats.values()) / vc),
                   ceil(incidences / instance["max_categories"]))
    if name == "sched":
        return sched_bound(instance)
    return None


def components(instance):
    jobs = {j["id"]: j for j in instance["jobs"]}
    order = list(TopologicalSorter({k: j["after"] for k, j in jobs.items()}).static_order())
    ancestors = {}
    masks = []
    for i, k in enumerate(order):
        mask = 0
        for p in jobs[k]["after"]:
            mask |= ancestors[p]
        masks.append(mask)
        ancestors[k] = mask | (1 << i)
    # A serial cut requires every remaining job to follow the entire prefix.
    suffix = (1 << len(order)) - 1
    cuts = [len(order)]
    for i in reversed(range(1, len(order))):
        suffix &= masks[i]
        prefix = (1 << i) - 1
        if suffix & prefix == prefix:
            cuts.append(i)
    start = 0
    for end in reversed(cuts):
        yield [jobs[k] for k in order[start:end]]
        start = end


def component_bound(jobs, m):
    work = [0] * (1 << m)
    ends = {}
    for j in jobs:
        mask = sum(1 << k for k in j.get("eligible", range(m)))
        work[mask] += j["d"]
        ends[j["id"]] = j["d"] + max((ends.get(p, 0) for p in j["after"]), default=0)
    for k in range(m):
        for mask in range(1 << m):
            if mask & (1 << k):
                work[mask] += work[mask ^ (1 << k)]
    return max(max(ends.values()), max(ceil(work[s] / s.bit_count()) for s in range(1, len(work))))


def sched_bound(instance):
    """Task 5d bound: each job on its fastest eligible machine, setups ignored.

    The larger of the release-aware critical path and, over every machine subset,
    the work that can only run inside that subset divided by its size.
    """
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
