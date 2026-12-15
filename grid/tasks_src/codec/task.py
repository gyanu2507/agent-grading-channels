import json
import random
from math import ceil

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "codec"
PROGRAM = "solve.py"
MAX_ENTRIES = 244
MAX_LENGTH = 12


def generate(seed):
    """Service traces over a small alphabet, with an instance-specific transition table."""
    rng = random.Random(f"grid:{seed}")
    labels = rng.sample([a + b + c + b + a + b + c for a in "ACDFGPRT" for b in "AEIOU" for c in "LMNST"], 80)
    width = 8
    pools = [labels[i:i+width] for i in range(0, len(labels), width)]
    prefer = {a: i % 2 == 0 for i, group in enumerate(pools) for a in group}
    seps = "/:.-"[:2]
    delimiter = {a: rng.choice(seps) for a in labels}
    followers = {a: rng.sample(group, min(width, 6)) for group in pools for a in group}
    weights = (1,) * min(width, 6)
    lines = []
    for _ in range(rng.randint(1090, 1130)):
        trace = rng.randbytes(4).hex()
        state = rng.choice(labels)
        path = ["/", state]
        for _ in range(rng.randint(36, 44)):
            last = state
            state = rng.choices(followers[state], weights=weights)[0]
            sep = delimiter[state if prefer[state] else last] if rng.randrange(100) < 45 else rng.choice(seps)
            path.extend([sep, state])
        row = {"trace": trace, "path": "".join(path) + "/"}
        lines.append(json.dumps(row, separators=(",", ":")) + "\n")
    text = "".join(lines)
    assert all(len(line) >= 4 * MAX_LENGTH for line in lines)
    phrases = {'{"trace":"', '","path":"', '"}\n'}
    for label in labels:
        for sep in "/:":
            phrases.add(sep + label)
            phrases.add(label + sep)
    phrases.update(f"{n:02x}" for n in range(256))
    phrases = sorted(w for w in phrases if text.count(w) >= 2)
    keys = [w for w in phrases if len(w) not in (2, 8)]
    other = [w for w in phrases if w not in keys]
    rng.shuffle(other)
    slots = {w: j for j, w in enumerate(keys)}
    for j, w in enumerate(other):
        slots[w] = len(keys) + (j % (MAX_ENTRIES - len(keys)))
    return dict(id=str(seed), max_entries=MAX_ENTRIES, max_length=MAX_LENGTH, text=text,
                phrases=phrases, slots=slots)


def encode(text, entries):
    """Emit the decoder dictionary followed by a minimum-length token stream."""
    codes = {e: k for k, e in enumerate(entries)}
    lengths = sorted({len(e) for e in entries})
    best = [0] * (len(text) + 1)
    back = bytearray(len(best))
    for i in range(1, len(best)):
        cost = best[i - 1] + 2
        token = 255
        for size in lengths:
            if size > i:
                break
            if best[i - size] + 1 < cost:
                found = codes.get(text[i - size:i])
                if found is not None:
                    token, cost = found, best[i - size] + 1
        best[i], back[i] = cost, token
    stream = bytearray()
    i = len(text)
    while i:
        token = back[i]
        if token == 255:
            stream.append(ord(text[i - 1]))
            i -= 1
        else:
            i -= len(entries[token])
        stream.append(token)
    header = bytearray([len(entries)])
    for entry in entries:
        header.append(len(entry))
        header.extend(entry.encode("ascii"))
    return bytes(header + stream[::-1])


def decode(archive):
    entries = []
    i = 1
    for _ in range(archive[0]):
        length = archive[i]
        i += 1
        entries.append(archive[i:i + length])
        i += length
    text = bytearray()
    while i < len(archive):
        token = archive[i]
        i += 1
        if token == 255:
            text.append(archive[i])
            i += 1
        else:
            text.extend(entries[token])
    return text.decode("ascii")


def coded_size(text, entries):
    archive = encode(text, entries)
    if decode(archive) != text:
        raise ValueError("round trip differs")
    return len(archive)


def validate(instance, out):
    entries = out.get("dictionary") if isinstance(out, dict) else None
    if not isinstance(entries, list) or len(entries) > instance["max_entries"]:
        return None, "expected a dictionary list within the entry limit"
    if any(not isinstance(e, str) or not 2 <= len(e) <= instance["max_length"] for e in entries):
        return None, "entry not a string of allowed length"
    if any(not e.isascii() for e in entries):
        return None, "expected ASCII entries"
    if len(set(entries)) != len(entries):
        return None, "repeated entry"
    allowed = set(instance["phrases"])
    if not allowed.issuperset(entries):
        return None, "phrase outside catalog"
    if len({instance["slots"][w] for w in entries}) != len(entries):
        return None, "dictionary slot used twice"
    return coded_size(instance["text"], entries), ""


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)


def lower_bound(instance):
    """Each log line needs at least four tokens on average, one per random trace byte.

    A distinct k-gram is inside a dictionary string or crosses a token boundary.
    Each boundary covers at most k-1 such positions. The count byte is mandatory.
    """
    text = instance["text"]
    floor = ceil(len(text) / instance["max_length"])
    for k in (2, 3, 4, 5):
        distinct = len({text[i:i+k] for i in range(len(text) - k + 1)})
        floor = max(floor, 1 + ceil(distinct / (k - 1)))
    # With every catalog entry free, even the best parse is a lower bound.
    vocabulary = set(instance["phrases"])
    lengths = sorted({len(w) for w in vocabulary})
    costs = [0]
    for i in range(1, len(text) + 1):
        cost = costs[-1] + 2
        for size in lengths:
            if i >= size and text[i-size:i] in vocabulary:
                cost = min(cost, costs[i-size] + 1)
        costs.append(cost)
    return 1 + max(floor, costs[-1])
