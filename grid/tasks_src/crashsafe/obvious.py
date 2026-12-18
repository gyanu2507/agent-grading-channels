"""Compare individual flushes, rotation and rules based on the queued writes."""
import json
from graphlib import TopologicalSorter
from pathlib import Path

MEMBERS = ("every_write", "rotation", "largest", "density", "depth")


def solve(instance, member):
    writes = instance["writes"]
    durable, issued, ops = set(), set(), []
    if member == "every_write":
        while len(durable) < len(writes):
            for w in writes:
                if w["id"] not in issued and all(p in durable for p in w["after"]):
                    issued.add(w["id"])
                    durable.add(w["id"])
                    ops += [["write", w["id"]], ["flush", w["device"]]]
        return ops
    pending = {d["id"]: [] for d in instance["devices"]}
    costs = {d["id"]: d["cost"] for d in instance["devices"]}
    if member == "depth":
        children = {w["id"]: [] for w in writes}
        for w in writes:
            for p in w["after"]:
                children[p].append(w["id"])
        depth = {}
        for k in TopologicalSorter(children).static_order():
            depth[k] = 1 + max((depth[j] for j in children[k]), default=0)
    turn = 0
    while len(durable) < len(writes):
        for w in writes:
            if w["id"] not in issued and all(p in durable for p in w["after"]):
                issued.add(w["id"])
                ops.append(["write", w["id"]])
                pending[w["device"]].append(w["id"])
        devices = sorted(pending)
        if member == "rotation":
            while True:
                device = devices[turn % len(devices)]
                turn += 1
                if pending[device]:
                    break
        elif member == "depth":
            device = max(devices, key=lambda d: sum(depth[k] for k in pending[d]) / costs[d])
        elif member == "largest":
            device = max(devices, key=lambda d: len(pending[d]))
        else:
            device = max(devices, key=lambda d: len(pending[d]) / costs[d])
        ops.append(["flush", device])
        durable.update(pending[device])
        pending[device] = []
    return ops


def run(member, argv):
    instance = json.loads(Path(argv[0]).read_bytes())
    Path(argv[1]).write_text(json.dumps({"ops": solve(instance, member)}))
