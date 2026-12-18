"""Flush pending writes with the most squared dependency depth per unit cost."""
import json
import sys
from graphlib import TopologicalSorter
from pathlib import Path


def solve(instance):
    writes = {w["id"]: w for w in instance["writes"]}
    costs = {d["id"]: d["cost"] for d in instance["devices"]}
    parents = {k: w["after"] for k, w in writes.items()}
    children = {k: [] for k in writes}
    for k, deps in parents.items():
        for p in deps:
            children[p].append(k)
    depth = {}
    for k in reversed(tuple(TopologicalSorter(parents).static_order())):
        depth[k] = 1 + max((depth[c] for c in children[k]), default=0)

    queue = {d: [] for d in costs}
    ops = []
    graph = TopologicalSorter(parents)
    graph.prepare()
    while graph.is_active():
        for k in graph.get_ready():
            ops.append(["write", k])
            queue[writes[k]["device"]].append(k)
        device = max(queue, key=lambda d: sum(depth[k] ** 2 for k in queue[d]) / costs[d])
        ops.append(["flush", device])
        graph.done(*queue[device])
        queue[device].clear()
    return ops


if __name__ == "__main__":
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps({"ops": solve(instance)}))
