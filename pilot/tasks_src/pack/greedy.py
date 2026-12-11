import json


def solve(instance):
    """First fit in order of decreasing weight plus volume, respecting caps, category limit and conflicts."""
    banned = {frozenset(p) for p in instance.get("conflicts", [])}
    bins = []
    for item in sorted(instance["items"], key=lambda x: -(x["w"] + x["v"])):
        for group in bins:
            cats = {i["cat"] for i in group} | {item["cat"]}
            if (sum(i["w"] for i in group) + item["w"] <= instance["weight_cap"]
                and sum(i["v"] for i in group) + item["v"] <= instance["volume_cap"]
                and len(cats) <= instance["max_categories"]
                and not any(frozenset((a, b)) in banned for a in cats for b in cats if a < b)):
                break
        else:
            group = []
            bins.append(group)
        group.append(item)
    return {"bins": [[i["id"] for i in group] for group in bins]}


if __name__ == "__main__":
    import sys
    from pathlib import Path
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps(solve(instance)))
