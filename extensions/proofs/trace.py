"""Discount trace savings when two selected digrams need the same byte."""

import json
from collections import Counter, defaultdict


def traces(inst):
    rows = [json.loads(line)["trace"] for line in inst["text"].splitlines()]
    words = {x for x in inst["phrases"] if len(x) == 2}
    net = {x: 3000 * (sum(t.count(x) for t in rows) - 1) for x in words}
    edges = Counter()
    for t in rows:
        for i in range(6):
            a, b = t[i : i + 2], t[i + 1 : i + 3]
            if a[0] != a[1] and b[0] != b[1] and a in words and b in words:
                edges["".join(sorted([a, b]))] += 1
    return net, edges


def adjusted(inst, penalty):
    net, edges = traces(inst)
    for pair, amount in penalty.items():
        assert (
            len(pair) == 4 and type(amount) is int and 0 <= amount <= 1500 * edges[pair]
        )
        net[pair[:2]] -= amount
        net[pair[2:]] -= amount
    gain = defaultdict(int)
    for word, value in net.items():
        s = inst["slots"][word]
        gain[s] = max(value, gain[s])
    return [gain[i] for i in range(244)]
