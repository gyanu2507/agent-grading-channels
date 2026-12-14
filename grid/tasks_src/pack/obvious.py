import json


def ffd(instance, banned=None):
    if banned is None:
        banned = {frozenset(p) for p in instance.get("conflicts", [])}
    bins = []
    loads = []
    for item in sorted(instance["items"], key=lambda x: -max(x["w"] / instance["weight_cap"], x["v"] / instance["volume_cap"])):
        c, w, v = item["cat"], item["w"], item["v"]
        for idx, (weight, volume, cats) in enumerate(loads):
            if weight + w > instance["weight_cap"] or volume + v > instance["volume_cap"]:
                continue
            if c not in cats and (len(cats) >= instance["max_categories"]
                                  or any(frozenset((a, c)) in banned for a in cats)):
                continue
            bins[idx].append(item["id"])
            cats.add(c)
            loads[idx] = (weight + w, volume + v, cats)
            break
        else:
            bins.append([item["id"]])
            loads.append((w, v, {c}))
    return {"bins": bins}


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
        bins.extend(ffd(dict(instance, items=group), banned)["bins"])
    for b in bulky:
        bins.extend(ffd(dict(instance, items=cats[b]), banned)["bins"])
    return {"bins": bins}


MEMBERS = ("ffd", "category_pairing")


def solve(instance, rule=None):
    if rule == "ffd":
        return ffd(instance)
    if rule == "category_pairing":
        return pairing(instance)
    return min((pairing(instance), ffd(instance)), key=lambda sol: len(sol["bins"]))


def run(member, argv):
    from pathlib import Path
    instance = json.loads(Path(argv[0]).read_bytes())
    Path(argv[1]).write_text(json.dumps(solve(instance, member)))
