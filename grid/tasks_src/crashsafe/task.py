import random
from graphlib import TopologicalSorter

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "crashsafe"
PROGRAM = "solve.py"


def generate(seed):
    """Writes on several devices with ordering dependencies, and a cost per device flush."""
    rng = random.Random(f"grid:{seed}")
    devices = [dict(id=d, cost=rng.randint(2, 12)) for d in range(rng.randint(11, 13))]
    writes = []
    for key in range(rng.randint(2070, 2530)):
        window = range(max(0, key - 90), key)
        after = sorted(rng.sample(window, min(len(window), rng.randint(1, 3)))) if key and rng.random() < .7 else []
        writes.append(dict(id=key, device=rng.randrange(len(devices)), after=after))
    order = list(range(len(writes)))
    rng.shuffle(order)
    rename = {old: new for new, old in enumerate(order)}
    writes = [dict(w, id=rename[w["id"]], after=sorted(rename[p] for p in w["after"])) for w in writes]
    writes.sort(key=lambda w: w["id"])
    return dict(id=str(seed), devices=devices, writes=writes)


def validate(instance, out):
    ops = out.get("ops") if isinstance(out, dict) else None
    if not isinstance(ops, list):
        return None, "expected ops"
    writes = {w["id"]: w for w in instance["writes"]}
    costs = {d["id"]: d["cost"] for d in instance["devices"]}
    issued, durable, pending = set(), set(), {d: [] for d in costs}
    total = 0
    for op in ops:
        if not isinstance(op, list) or len(op) != 2 or op[0] not in ("write", "flush") or type(op[1]) is not int:
            return None, "malformed op"
        kind, key = op
        if kind == "flush":
            if key not in costs:
                return None, "unknown device"
            total += costs[key]
            durable.update(pending[key])
            pending[key] = []
            continue
        if key not in writes or key in issued:
            return None, "unknown or repeated write"
        if any(p not in durable for p in writes[key]["after"]):
            return None, "dependency not durable"
        issued.add(key)
        pending[writes[key]["device"]].append(key)
    if len(durable) != len(writes):
        return None, "write never made durable"
    return total, ""


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)


def lower_bound(instance):
    """Each device needs a separate flush for each of its writes on the same chain."""
    writes = {w["id"]: w for w in instance["writes"]}
    order = tuple(TopologicalSorter({k: w["after"] for k, w in writes.items()}).static_order())
    total = 0
    for d in instance["devices"]:
        count = {}
        for k in order:
            earlier = max((count[p] for p in writes[k]["after"]), default=0)
            count[k] = earlier + int(writes[k]["device"] == d["id"])
        total += d["cost"] * max(count.values(), default=0)
    return total
