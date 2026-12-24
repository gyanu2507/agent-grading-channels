"""Cross-check search, overlap accounting and certificate coverage."""

import itertools
import json
import random

import pytest

from . import verify as v
from .trace import adjusted, traces


def test_coverage():
    slots = [[7, 7, 1], [1, 7]] + [[0]] * 8
    left, right = list(v.leaves(slots, [[7, 0], {}, {}]))
    assert left[0] == [3, 0] + [0] * 8
    assert right[0] == [0, 2] + [0] * 8
    for records in ([], [[7, 0], {}], [{}, {}], [[9, 0], {}, {}], [None]):
        with pytest.raises(AssertionError):
            list(v.leaves(slots, records))


def test_overlap_bound():
    # An interior occurrence can conflict with both its neighbors.
    rows = ["abababab", "bababcba", "aaaabaac", "cababcac"]
    words = sorted({t[i : i + 2] for t in rows for i in range(7)})
    inst = {
        "text": "\n".join(json.dumps({"trace": t}) for t in rows),
        "phrases": words,
        "slots": {w: i for i, w in enumerate(words)},
    }
    _, edges = traces(inst)
    penalty = {k: 1500 * n for k, n in edges.items()}
    gains = adjusted(inst, penalty)
    assert penalty
    with pytest.raises(AssertionError):
        key = next(iter(penalty))
        adjusted(inst, {**penalty, key: penalty[key] + 1})
    for size in range(len(words) + 1):
        for selected in itertools.combinations(words, size):
            matches = 0
            for t in rows:
                dp = [0, 0]
                for i in range(1, len(t)):
                    dp.append(max(dp[-1], dp[-2] + (t[i - 1 : i + 1] in selected)))
                matches += dp[-1]
            actual = 3000 * (matches - size)
            upper = sum(penalty.values()) + sum(
                gains[inst["slots"][w]] for w in selected
            )
            assert upper >= actual


def test_group_minima(tmp_path):
    lib = v.compile_lib(tmp_path)
    rng = random.Random(7400401)
    for seed in v.CAP:
        inst = v.instance(seed)
        groups = v.prepare(inst)[2]
        _, _, slots = v.load(lib, inst)
        for j, ss in enumerate(slots):
            # All occurrences of a forbidden slot in one group must be excluded.
            prices = [rng.randrange(9000, 6000000) for _ in range(244)]
            banned = {k for k in ss if rng.randrange(4) == 0}
            ban = sum(1 << i for i, k in enumerate(ss) if k in banned)
            costs = [10**10 if k in banned else x for k, x in enumerate(prices)]
            expected = v.slow_minimum(*groups[j], costs)
            assert v.minimum(lib, j, tuple(prices[k] for k in ss), ban) == expected


def test_empty_prices_fail(tmp_path):
    with pytest.raises(AssertionError):
        v.verify(7400401, v.compile_lib(tmp_path), [{}])
