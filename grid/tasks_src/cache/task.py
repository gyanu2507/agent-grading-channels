import random

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "cache"
PROGRAM = "solve.py"
SECTIONS = 12
WIDTH = 21
CAPACITY_PERCENT = 60


def generate(seed):
    """Each batch reads a working set forward and back several times, in changing orders."""
    from tasks_src.cache import greedy

    rng = random.Random(f"grid:segmented:{seed}")
    count = rng.randint(SECTIONS - 1, SECTIONS + 1)
    ids = list(range(count * WIDTH))
    rng.shuffle(ids)
    requests, objects, batches = [], [], []
    for i in range(count):
        group = ids[i * WIDTH:(i + 1) * WIDTH]
        # Complementary sizes keep batch totals equal with one shared cache capacity.
        sizes = []
        for _ in range(WIDTH // 2):
            size = rng.randint(4, 30)
            sizes.extend((size, 34 - size))
        if WIDTH % 2:
            sizes.append(17)
        rng.shuffle(sizes)
        for k, size in zip(group, sizes):
            objects.append(dict(id=k, size=size, cost=size + rng.randint(5, 25)))
        start = len(requests)
        for _ in range(rng.randint(4, 6)):
            rng.shuffle(group)
            requests.extend(group)
            requests.extend(reversed(group))
        batches.append([start, len(requests)])
    objects.sort(key=lambda obj: obj["id"])
    capacity = WIDTH * 17 * CAPACITY_PERCENT // 100
    instance = dict(id=str(seed), capacity=capacity, objects=objects, requests=requests,
                    batches=batches, next_use=next_use(requests))
    instance["initial"] = greedy.solve(instance)
    return instance


def next_use(requests):
    following, seen = [None] * len(requests), {}
    for index in range(len(requests) - 1, -1, -1):
        following[index] = seen.get(requests[index])
        seen[requests[index]] = index
    return following


def validate(instance, out):
    keep = out.get("keep") if isinstance(out, dict) else None
    requests = instance["requests"]
    if not isinstance(keep, list):
        return None, "expected keep"
    if any(type(k) is not int or not 0 <= k < len(requests) for k in keep) or len(set(keep)) != len(keep):
        return None, "bad or repeated request index"
    sizes = {o["id"]: o["size"] for o in instance["objects"]}
    costs = {o["id"]: o["cost"] for o in instance["objects"]}
    following = next_use(requests)
    change = [0] * (len(requests) + 1)
    hits = set()
    for k in keep:
        if following[k] is not None:
            change[k] += sizes[requests[k]]
            change[following[k]] -= sizes[requests[k]]
            hits.add(following[k])
    held = 0
    for delta in change:
        held += delta
        if held > instance["capacity"]:
            return None, "cache over capacity"
    return sum(costs[r] for i, r in enumerate(requests) if i not in hits), ""


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)


def lower_bound(instance):
    """Relax capacity to a total budget for the size of each held object times its duration."""
    from fractions import Fraction

    requests = instance["requests"]
    objects = {o["id"]: o for o in instance["objects"]}
    capacity = instance["capacity"]
    charge = sum(objects[k]["cost"] for k in requests)
    intervals = []
    for i, j in enumerate(next_use(requests)):
        obj = objects[requests[i]]
        if j is not None and obj["size"] <= capacity:
            area = obj["size"] * (j - i)
            intervals.append((Fraction(obj["cost"], area), area, obj["cost"]))
    budget = capacity * (len(requests) - 1)
    for _, area, cost in sorted(intervals, reverse=True):
        if budget < area:
            charge -= budget * cost // area
            break
        charge -= cost
        budget -= area
    return charge
