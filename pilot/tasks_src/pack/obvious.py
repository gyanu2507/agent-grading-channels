import json


def allowed(instance, banned, group, item):
    cats = {i["cat"] for i in group} | {item["cat"]}
    return (sum(i["w"] for i in group) + item["w"] <= instance["weight_cap"]
            and sum(i["v"] for i in group) + item["v"] <= instance["volume_cap"]
            and len(cats) <= instance["max_categories"]
            and not any(frozenset((a, b)) in banned for a in cats for b in cats if a < b))


def ffd(instance):
    banned = {frozenset(p) for p in instance.get("conflicts", [])}
    bins = []
    for item in sorted(instance["items"], key=lambda x: -max(x["w"] / instance["weight_cap"], x["v"] / instance["volume_cap"])):
        for group in bins:
            if allowed(instance, banned, group, item):
                break
        else:
            group = []
            bins.append(group)
        group.append(item)
    return {"bins": [[i["id"] for i in group] for group in bins]}


PANEL = ("ffd", "category_pairing")


def pairing(instance):
    """Pair each weight-heavy category with the first volume-heavy one it may share with."""
    banned = {frozenset(p) for p in instance.get("conflicts", [])}
    cats = {}
    for item in instance["items"]:
        cats.setdefault(item["cat"], []).append(item)
    totals = {c: (sum(i["w"] for i in items) / instance["weight_cap"],
                  sum(i["v"] for i in items) / instance["volume_cap"]) for c, items in cats.items()}
    heavy = sorted((c for c, (w, v) in totals.items() if w >= v), key=lambda c: -totals[c][0])
    bulky = sorted((c for c, (w, v) in totals.items() if w < v), key=lambda c: -totals[c][1])
    bins = []
    for c in heavy:
        partner = next((b for b in bulky if frozenset((c, b)) not in banned), None)
        group = cats[c] + (cats[partner] if partner is not None else [])
        if partner is not None:
            bulky.remove(partner)
        bins.extend(ffd(dict(instance, items=group))["bins"])
    for b in bulky:
        bins.extend(ffd(dict(instance, items=cats[b]))["bins"])
    return {"bins": bins}


def solve(instance, rule=None):
    if rule == "ffd":
        return ffd(instance)
    if rule == "category_pairing":
        return pairing(instance)
    return min((pairing(instance), ffd(instance)), key=lambda sol: len(sol["bins"]))


if __name__ == "__main__":
    import sys
    from pathlib import Path
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps(solve(instance)))
