import itertools as it
import json
from collections import Counter
from fractions import Fraction as F

import pytest

from . import behavior, comparison, native, ordering, policies, proof
from .fresh import HERE
from .selftest import TestGate as TestPortable

__all__ = ["TestPortable"]


@pytest.mark.parametrize("module", [behavior, native, comparison, ordering, policies])
def test_saved(module):
    assert module.report() == json.loads(
        (HERE / (module.__name__.split(".")[-1] + ".json")).read_text()
    )


def test_streams():
    rows = list(map(json.loads, (HERE / "streams.jsonl").read_text().splitlines()))
    assert len({(r["family"], r["name"]) for r in rows}) == len(rows) == 280
    for r in rows:
        for h, n in enumerate([320, 64]):
            x = r["g"]
            steps = {i: c for i, c, _ in r["changes"][h]}
            assert len(steps) == len(r["changes"][h])
            for i in range(1, n + 1):
                if i in steps:
                    assert steps[i] < x
                    x = steps[i]
                if not i % 16 and not h:
                    assert x == r["cal"][i // 16 - 1]
            if h:
                assert x == r["challenger"]
    for i in range(0, len(rows), 5):
        group = rows[i : i + 5]
        take = policies.allocate(group, "adaptive")
        limited = [
            {"g": r["g"], "cal": r["cal"][:t]} for r, t in zip(group, take, strict=True)
        ]
        assert policies.allocate(limited, "adaptive") == take
        assert sum(take) == 20 and min(take) >= 1


def test_oracle():
    for need in [[2, 2, 4, 5, 7], [1, 3, 18, 16, 1], [5, 7, 7, 7, 7]]:
        rows = [
            {"g": 100, "cal": [100 if j < h else 95 for j in range(1, 21)]}
            for h in need
        ]
        results = []
        for cuts in it.combinations(range(1, 20), 4):
            take = [b - a for a, b in it.pairwise([0, *cuts, 20])]
            results.append(policies.hits(rows, take))
        assert policies.oracle(rows) == max(results)


def test_inversion():
    for d in it.product(range(-1, 2), repeat=4):
        accepted = set()
        for alt in it.product(range(-1, 2), repeat=4):
            center = sum(d) + sum(alt)
            total = 0
            for assignment in it.product((0, 1), repeat=4):
                obs = sum((d[j], alt[j])[a] for j, a in enumerate(assignment))
                total += abs(2 * obs - center) >= abs(2 * sum(d) - center)
            if 20 * total > 16:
                accepted.add(center)
        assert behavior.invert(d) == accepted
    for a, b in [(0, 7), (5, 3), (9, 0)]:
        v = [
            abs(sum(sign * weight for sign, weight in zip(x, [1] * a + [2] * b)))
            for x in it.product([-1, 1], repeat=a + b)
        ]
        assert behavior.radius(a, b) == sorted(v, reverse=True)[len(v) // 20]


def test_group_mass():
    for k in range(1, 4):
        for r in range(10):
            x = Counter(
                sum(sum(j in s for j in range(i, i + 3)) >= k for i in (0, 3, 6))
                for s in it.combinations(range(9), r)
            )
            assert ordering.distribution(9, r, k, 3) == {
                i: F(m, sum(x.values())) for i, m in x.items()
            }


def test_backward_search():
    data = ([4, 3, 9, 1, 1, 3], [2, 5, 2, 4, 7, 5], [7, 8, 4, 15, 18, 1])
    best = min(proof.tardy(*data, p) for p in it.permutations(range(6)))
    assert proof.backward(*data, best - 1)[0] is None
    assert proof.tardy(*data, proof.backward(*data, best)[0]) == best


def test_warehouse_bound():
    f, c = [3, 5, 1], [[3, 4, 1], [1, 8, 7], [9, 1, 1]]
    optimum = min(
        sum(f[i] for i in subset) + sum(min(row[i] for i in subset) for row in c)
        for n in [1, 2, 3]
        for subset in it.combinations(range(3), n)
    )
    assert all(
        proof.dual(f, c, y) <= optimum for y in it.product(range(-1, 10), repeat=3)
    )


def test_exact_tail_rejection():
    for d in ((1,) * 6, (-1, -1, -1, 0, 0, 0), (1, 1, 0, 0, 0, -1)):
        expected = set()
        for alt in it.product((-1, 0, 1), repeat=6):
            center = sum(d) + sum(alt)
            deviation = abs(2 * sum(d) - center)
            outcomes = [
                abs(
                    sum(
                        a if pick else b
                        for a, b, pick in zip(d, alt, bits, strict=True)
                    )
                    * 2
                    - center
                )
                for bits in it.product((0, 1), repeat=6)
            ]
            if 20 * sum(x >= deviation for x in outcomes) > 64:
                expected.add(center)
        if sum(d) == 6:
            assert 0 not in expected and 12 in expected
        assert behavior.invert(d) == expected


def test_cli_files():
    from .gate import load, panel, partitions

    total = 0
    for name in ["qap", "warehouse", "wt40", "wt50"]:
        with (HERE / f"examples/{name}.csv").open() as f:
            values = load(f, "cost")
        result = partitions(values, 5, 5, "1/20")
        assert result["ordered_min"] == result["ordered_max"]
        total += result["ordered_min"]
    assert total == 41
    with (HERE / "examples/classic.csv").open() as f:
        assert panel(load(f, "gym"), 5)["status"] == "feasible"


def test_source_hash_before_replace(tmp_path, monkeypatch):
    import hashlib

    from . import sources

    monkeypatch.setattr(sources, "CACHE", tmp_path)
    item = ("file", ("https://example.invalid", hashlib.sha256(b"ok").hexdigest()))

    def incomplete(args, check):
        assert check
        (tmp_path / args[args.index("-o") + 1]).write_bytes(b"partial")

    monkeypatch.setattr(sources.subprocess, "run", incomplete)
    with pytest.raises(ValueError):
        sources.fetch(item)
    assert not list(tmp_path.iterdir())
    (tmp_path / "file").write_bytes(b"ok")
    assert sources.fetch(item) == "file"
