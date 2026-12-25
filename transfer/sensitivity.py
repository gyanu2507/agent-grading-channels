"""Find exact reversal counts for every common choice of revised prompt checks."""

from collections import Counter
from itertools import combinations


def frontier(before, after):
    names = sorted(before)
    changed = sorted(set().union(*(before[n] ^ after[n] for n in names)))
    changes = {
        n: [int(k in after[n]) - int(k in before[n]) for k in changed] for n in names
    }
    pairs = []
    distinct = 0
    for a, b in combinations(names, 2):
        if len(before[a]) == len(before[b]):
            continue
        distinct += 1
        if len(before[a]) < len(before[b]):
            a, b = b, a
        gap = len(before[a]) - len(before[b])
        delta = [x - y for x, y in zip(changes[a], changes[b], strict=True)]
        if gap + sum(min(0, v) for v in delta) < 0:
            pairs.append((a, b, gap, delta))
    if len(changed) > 20:
        raise ValueError("At most 20 changed prompts for enumeration")
    possible = Counter()
    max_flips = -1
    shortest = None
    # Traverse the Boolean cube in Gray order. Each step toggles one shared rule.
    gaps = [p[2] for p in pairs]
    prev = 0
    for i in range(1 << len(changed)):
        mask = i ^ (i >> 1)
        if i:
            flip = prev ^ mask
            j = flip.bit_length() - 1
            direction = 1 if mask & flip else -1
            for k, p in enumerate(pairs):
                gaps[k] += direction * p[3][j]
        prev = mask
        n = sum(x < 0 for x in gaps)
        possible[n] += 1
        if n > max_flips or (n == max_flips and mask.bit_count() < len(shortest)):
            max_flips = n
            shortest = [x for j, x in enumerate(changed) if mask & (1 << j)]
    return {
        "changeable_keys": changed,
        "distinct": distinct,
        "pairs_with_possible_reversal": [[a, b] for a, b, _, _ in pairs],
        "histogram": {str(n): v for n, v in sorted(possible.items())},
        "max": max_flips,
        "shortest_maximizer": shortest,
    }
