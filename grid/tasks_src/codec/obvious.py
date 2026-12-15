"""Select phrases by frequency, standalone savings, or field and path pairs."""
import json
from pathlib import Path

MEMBERS = ("frequency", "savings", "pairs", "prefix", "suffix")


def solve(instance, member):
    text = instance["text"]
    count = {w: text.count(w) for w in instance["phrases"]}
    if member == "frequency":
        key = lambda w: count[w]
    elif member == "savings":
        key = lambda w: (2 * len(w) - 1) * count[w] - len(w) - 1
    elif member in ("prefix", "suffix"):
        side = 0 if member == "prefix" else -1
        key = lambda w: (w[side] in "/:.-", count[w])
    else:
        key = lambda w: (w in ('{"trace":"', '","path":"', '"}\n'), len(w) == 2, count[w])
    best = {}
    for w in sorted(count, key=key, reverse=True):
        best.setdefault(instance["slots"][w], w)
    return list(best.values())


def run(member, argv):
    instance = json.loads(Path(argv[0]).read_bytes())
    Path(argv[1]).write_text(json.dumps({"dictionary": solve(instance, member)}))
