"""Check a partition of dictionary choices using integer group minima."""

import argparse
import ctypes as ct
import functools
import gzip
import json
import operator
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from paper.panels.codec_bound import minimum as slow_minimum
from paper.panels.codec_bound import modules, prepare
from paper.panels.panel_check import codec_greedy

from .trace import adjusted

HERE = Path(__file__).resolve().parent
CAP = {7400343: 112072, 7400401: 106999, 7400497: 117479}


def load(lib, inst):
    base, gains, groups = prepare(inst)
    slots = []
    for j, (terms, paths) in enumerate(groups):
        ids = functools.reduce(operator.iadd, map(list, terms), [])
        slots.append(ids)
        pos = [[0] * len(paths) for _ in range(32)]
        assert len(paths) <= 132 and len(ids) == 32
        for n, path in enumerate(paths):
            assert len(path) < 63
            for b, (x, l, r) in enumerate(path):
                pos[4 * x + l][n] |= 1 << b
                pos[4 * x + r][n] |= 1 << b
        if lib is None:
            continue
        lib.setup(
            j,
            len(paths),
            (ct.c_int * 32)(*[ids.index(s) for s in ids]),
            (ct.c_uint64 * (len(paths) * 32))(
                *functools.reduce(operator.iadd, pos, [])
            ),
        )
    return base, gains, slots


def compile_lib(folder):
    target = Path(folder) / "groups.so"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O3",
            "-fPIC",
            "-shared",
            str(HERE / "groups.cpp"),
            "-o",
            str(target),
        ],
        check=True,
    )
    lib = ct.CDLL(str(target))
    lib.solve.restype = ct.c_longlong
    return lib


@functools.lru_cache(maxsize=4096)
def minimum(lib, j, p, ban):
    assert all(type(v) is int and 0 <= v <= 20000000 for v in p)
    out = (ct.c_uint * 2)()
    lib.solve(j, (ct.c_int * 32)(*p), ct.c_uint(ban), 1000000000, out)
    assert out[0] < 1000000000
    return out[0]


def leaves(slots, records):
    it = iter(records)

    def visit(bans):
        row = next(it, None)
        if isinstance(row, list):
            k, j = row
            assert type(j) is int and type(k) is int and 0 <= j < 10 and k in slots[j]
            for side in (True, False):
                masks = bans.copy()
                for h, ss in enumerate(slots):
                    if (h == j) == side:
                        masks[h] |= sum(1 << i for i, s in enumerate(ss) if s == k)
                yield from visit(masks)
        else:
            assert isinstance(row, dict), "Missing leaf"
            yield bans, row

    yield from visit([0] * 10)
    assert not list(it), "Trailing proof records"


def instance(seed):
    folder = HERE.parents[1] / "paper/panels"
    if (folder / "family_codec.py").exists():
        sys.path.insert(0, str(folder))
    task, _ = modules("codec")
    inst = task.generate(seed)
    cost, error = task.validate(inst, codec_greedy(inst))
    assert not error and 19 * cost // 20 == CAP[seed]
    return inst


def initialize(inst, library):
    global state
    lib = ct.CDLL(str(library)) if library else None
    minimum.cache_clear()
    base, gains, slots = load(lib, inst)
    groups = prepare(inst)[2] if lib is None else None
    state = base, gains, slots, groups, inst, lib


def evaluate(item):
    bans, row = item
    base, gains, slots, groups, inst, lib = state
    rebates = [1000 * g for g in gains]
    fixed = 1000 * base
    if "penalty" in row:
        rebates = adjusted(inst, row["penalty"])
        fixed = 1000 * (base + sum(gains)) - sum(rebates) - sum(row["penalty"].values())
        row = row["prices"]
    price = [0] * 244
    for s, v in row.items():
        assert 0 <= int(s) < 244 and type(v) is int and v >= 0
        price[int(s)] = v
    total = fixed - sum(price)
    for j, ss in enumerate(slots):
        charges = [price[s] + 9000 + rebates[s] for s in ss]
        if groups is None:
            total += minimum(lib, j, tuple(charges), bans[j])
        else:
            costs = [0] * 244
            for i, s in enumerate(ss):
                costs[s] = 10**10 if bans[j] >> i & 1 else charges[i]
            total += slow_minimum(*groups[j], costs)
    return total


def verify(seed, lib, records, workers=1):
    assert __debug__ and workers >= 1
    inst = instance(seed)
    slots = load(None, inst)[2]
    items = leaves(slots, records)
    args = inst, lib._name if lib else None

    def check(values):
        bound = None
        for count, total in enumerate(values, 1):
            assert total > CAP[seed] * 1000, (count, total)
            bound = total if bound is None else min(bound, total)
        assert bound is not None
        return {
            "leaves": count,
            "minimum_millibytes": bound,
            "lower_bound": -(-bound // 1000),
            "limit": CAP[seed],
        }

    if workers == 1:
        initialize(*args)
        return check(map(evaluate, items))
    with ProcessPoolExecutor(workers, initializer=initialize, initargs=args) as pool:
        return check(pool.map(evaluate, items, chunksize=32))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("seeds", nargs="*", type=int)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--python", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    with tempfile.TemporaryDirectory() as folder:
        lib = None if args.python else compile_lib(folder)
        for seed in args.seeds or list(CAP):
            with gzip.open(HERE / f"{seed}.jsonl.gz", "rt") as f:
                print(
                    seed,
                    json.dumps(
                        verify(seed, lib, map(json.loads, f), args.workers),
                        sort_keys=True,
                    ),
                    flush=True,
                )


if __name__ == "__main__":
    main()
