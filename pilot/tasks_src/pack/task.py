import random

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "pack"
PROGRAM = "solve.py"


def generate(seed):
    """Two-dimensional bins, at most two categories per bin, and conflicting category pairs.

    Task 5d: each category is weight-heavy or volume-heavy, so good bins pair the two
    kinds. A random share of the cross-kind pairs conflict, which the simple bounds
    (weight, volume, category count) can't see.
    """
    rng = random.Random(seed)
    items = []
    heavy = []
    for category in range(rng.randint(34, 40)):
        weight_heavy = rng.random() < .5
        heavy.append(weight_heavy)
        for _ in range(rng.randint(5, 9)):
            major, minor = rng.randint(18, 34), rng.randint(5, 14)
            w, v = (major, minor) if weight_heavy else (minor, major)
            items.append(dict(w=w, v=v, cat=category))
    conflicts = [[a, b] for a in range(len(heavy)) for b in range(a + 1, len(heavy))
                 if heavy[a] != heavy[b] and rng.random() < .35]
    rng.shuffle(items)
    return dict(id=str(seed), weight_cap=100, volume_cap=100, max_categories=2, conflicts=conflicts,
                items=[dict(item, id=i) for i, item in enumerate(items)])


def validate(instance, out):
    bins = out.get("bins") if isinstance(out, dict) else None
    if not isinstance(bins, list) or not bins:
        return None, "expected bins"
    items = {item["id"]: item for item in instance["items"]}
    banned = {frozenset(pair) for pair in instance.get("conflicts", [])}
    seen = set()
    for group in bins:
        if not isinstance(group, list) or not group:
            return None, "empty or malformed bin"
        weight = volume = 0
        categories = set()
        for key in group:
            if type(key) is not int or key not in items or key in seen:
                return None, "unknown or repeated item"
            seen.add(key)
            item = items[key]
            weight += item["w"]
            volume += item["v"]
            categories.add(item["cat"])
        if weight > instance["weight_cap"] or volume > instance["volume_cap"] or len(categories) > instance["max_categories"]:
            return None, "bin limit exceeded"
        if banned and any(frozenset((a, b)) in banned for a in categories for b in categories if a < b):
            return None, "conflicting categories share a bin"
    return (len(bins), "") if len(seen) == len(items) else (None, "missing item")


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)
