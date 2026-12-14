import json


def solve(instance):
    """First fit in order of decreasing weight plus volume, respecting caps, category limit and conflicts."""
    banned = {frozenset(p) for p in instance.get("conflicts", [])}
    bins = []
    loads = []
    for item in sorted(instance["items"], key=lambda x: -(x["w"] + x["v"])):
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


if __name__ == "__main__":
    import sys
    from pathlib import Path
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps(solve(instance)))
