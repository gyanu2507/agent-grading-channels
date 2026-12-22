"""Verify lower bounds for the three open compression inputs using integer slot prices."""

import json
import string
from pathlib import Path

if __package__:
    from .panel_check import modules
else:
    from panel_check import modules

HERE = Path(__file__).resolve().parent
SCALE = 1000
HEADERS = ('{"trace":"', '","path":"', '"}\n')


def prepare(inst):
    slots = inst["slots"]
    words = set(inst["phrases"])
    assert set(slots) == words and inst["max_entries"] == 244
    assert all(0 <= j < 244 for j in slots.values())
    for h in HEADERS:
        assert list(slots.values()).count(slots[h]) == 1
    traces = []
    paths = []
    components = []
    vocabulary = set(HEADERS)
    for line in inst["text"].splitlines(keepends=True):
        row = json.loads(line)
        t, path = row["trace"], row["path"]
        assert line == HEADERS[0] + t + HEADERS[1] + path + HEADERS[2]
        assert len(t) == 8 and set(t) <= set("0123456789abcdef")
        assert len(path) % 8 == 1 and set(path[::8]) <= set("/:")
        labels = {path[j + 1 : j + 8] for j in range(0, len(path) - 1, 8)}
        assert all(
            len(x) == 7 and set(x) <= set(string.ascii_uppercase) for x in labels
        )
        for group in list(components):
            if group & labels:
                components.remove(group)
                labels.update(group)
        components.append(labels)
        traces.append(t)
        paths.append(path)
    assert len(components) == 10 and all(len(group) == 8 for group in components)
    groups = []
    membership = {}
    for group in components:
        terms = []
        for x in sorted(group):
            variants = ("/" + x, ":" + x, x + "/", x + ":")
            vocabulary.update(variants)
            terms.append(tuple(slots[w] for w in variants))
            membership[x] = (len(groups), len(terms) - 1)
        groups.append((terms, []))
    gains = [0] * 244
    for w in words:
        if len(w) == 2:
            assert set(w) <= set("0123456789abcdef")
            vocabulary.add(w)
            k = slots[w]
            gains[k] = max(gains[k], 3 * sum(t.count(w) for t in traces) - 3)
    assert words == vocabulary
    base = 1 + sum(len(h) + 1 for h in HEADERS) - sum(gains)
    for path in paths:
        g = membership[path[1:8]][0]
        seq = []
        for j in range(0, len(path) - 1, 8):
            group, label = membership[path[j + 1 : j + 8]]
            assert g == group
            seq.append((label, int(path[j] == ":"), 2 + int(path[j + 8] == ":")))
        groups[g][1].append(seq)
        base += 16 + 3 + len(seq) + 2
    return base, gains, groups


def misses(active, no_left, right):
    # A right match consumes the next separator. Carries propagate through
    # runs that can use a right match. A zero bit separates consecutive paths.
    forced = no_left & right
    previous = (right + forced) ^ right ^ forced
    return ((no_left | previous) & ~right & active).bit_count()


def minimum(terms, paths, charges):
    positions = [[0] * 4 for _ in terms]
    bit = 1
    for path in paths:
        for label, left, right in path:
            positions[label][left] |= bit
            positions[label][right] |= bit
            bit <<= 1
        bit <<= 1
    branches = []
    for slots, p in zip(terms, positions, strict=True):
        options = []
        active = p[0] | p[1]
        for m in range(16):
            indices = [slots[h] for h in range(4) if m >> h & 1]
            if len(set(indices)) != len(indices):
                continue
            absent = (0 if m & 1 else p[0]) | (0 if m & 2 else p[1])
            right = (p[2] if m & 4 else 0) | (p[3] if m & 8 else 0)
            charge = sum(charges[k] for k in indices)
            floor = charge + 15 * SCALE * (absent & ~right).bit_count()
            options.append((floor, charge, sum(1 << k for k in indices), absent, right))
        branches.append((active, sorted(options)))
    branches.sort(
        key=lambda v: v[1][min(5, len(v[1]) - 1)][0] - v[1][0][0], reverse=True
    )
    floor = [0] * (len(terms) + 1)
    for j in reversed(range(len(terms))):
        floor[j] = floor[j + 1] + branches[j][1][0][0]
    best = 15 * SCALE * sum(map(len, paths))

    def visit(j, used, charge, active, absent, right, loss):
        nonlocal best
        if j == len(branches):
            best = min(best, charge + loss)
            return
        at, options = branches[j]
        # Dropping unassigned labels splits the path into independent runs.
        # Only labels with no possible match contribute to the remaining floor.
        base = charge + loss + floor[j + 1]
        for bound, price, mask, left_missing, use_right in options:
            if base + bound >= best:
                break
            if mask & used:
                continue
            a, l, r = active | at, absent | left_missing, right | use_right
            penalty = 15 * SCALE * misses(a, l, r)
            if charge + price + penalty + floor[j + 1] < best:
                visit(j + 1, used | mask, charge + price, a, l, r, penalty)

    visit(0, 0, 0, 0, 0, 0, 0)
    return best


def bound(inst, prices):
    assert len(prices) == 244 and all(type(x) is int and x >= 0 for x in prices)
    base, gains, groups = prepare(inst)
    charges = [(9 + v) * SCALE + p for p, v in zip(prices, gains, strict=True)]
    total = base * SCALE - sum(prices)
    for terms, paths in groups:
        total += minimum(terms, paths, charges)
    return -(-total // SCALE)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    task, _ = modules("codec")
    records = json.loads((HERE / "slot-prices.json").read_text())
    for seed, prices in records.items():
        print(seed, bound(task.generate(int(seed)), prices), flush=True)
