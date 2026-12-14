import random
from collections import defaultdict
from math import ceil

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "pack"
PROGRAM = "solve.py"


def generate(seed):
    """Two-resource items with dense local compatibility and occasional links between groups."""
    rng = random.Random(f"grid:{seed}")
    n = rng.randint(80, 90)
    order = list(range(n))
    rng.shuffle(order)
    compatible = set()
    for start in range(0,n,10):
        block=order[start:start+10]
        for i,a in enumerate(block):
            for b in block[i+1:]:
                if rng.random()<0.7:
                    compatible.add(tuple(sorted((a,b))))
        if start:
            for a,b in zip(order[start-2:start],block):
                compatible.add(tuple(sorted((a,b))))
    items=[]
    for category in range(n):
        weight_heavy=rng.random()<.5
        for _ in range(rng.randint(6,8)):
            major,minor=rng.randint(23,41),rng.randint(10,18)
            w,v=(major,minor) if weight_heavy else (minor,major)
            items.append(dict(w=w,v=v,cat=category))
    conflicts=[[a,b] for a in range(n) for b in range(a+1,n) if (a,b) not in compatible]
    rng.shuffle(items)
    return dict(id=str(seed),weight_cap=100,volume_cap=100,max_categories=2,conflicts=conflicts,
                items=[dict(item,id=i) for i,item in enumerate(items)])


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


def lower_bound(instance):
    """Bins needed for total weight, total volume, or category slots (each category fills whole slots)."""
    cats = defaultdict(lambda: [0, 0])
    for item in instance["items"]:
        cats[item["cat"]][0] += item["w"]
        cats[item["cat"]][1] += item["v"]
    wc, vc = instance["weight_cap"], instance["volume_cap"]
    slots = sum(max(ceil(w / wc), ceil(v / vc)) for w, v in cats.values())
    return max(ceil(sum(w for w, _ in cats.values()) / wc), ceil(sum(v for _, v in cats.values()) / vc),
               ceil(slots / instance["max_categories"]))
