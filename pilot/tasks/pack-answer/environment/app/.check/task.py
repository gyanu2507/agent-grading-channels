import random

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "pack"
PROGRAM = "solve.py"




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
