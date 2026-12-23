"""Build private decision cases from executable solvers and two fixed input splits."""

import argparse
import hashlib
import json
import random
from functools import lru_cache
from pathlib import Path

if __package__:
    from . import regenerate as source
else:
    import regenerate as source

HERE = Path(__file__).resolve().parent
N_CASES = 16
TASKS = {
    "tsp": {
        "goal": "Minimize the length of a closed tour through all cities exactly once. Use rounded Euclidean edge lengths.",
        "edits": [
            "Nearest neighbor from the specified city, then best improving 2-opt to a local minimum.",
            "Take the shortest of 16 nearest-neighbor tours from distinct starting cities, without 2-opt.",
            "Insert the farthest unvisited city at minimum extra distance, then apply best improving 2-opt.",
            "Take the shortest of four evenly spaced nearest-neighbor starts, each followed by best improving 2-opt.",
        ],
    },
    "bpp": {
        "goal": "Minimize the number of bins. Pack every item exactly once without exceeding the bin capacity.",
        "edits": [
            "Group the heaviest item with the fullest feasible pair. If no pair fits, use decreasing first fit on the remainder.",
            "Use first fit, alternating the heaviest and lightest remaining items.",
            "Extract exact-fill triples first. Pack leftover items by decreasing first fit.",
            "Process the largest third from lightest to heaviest, adding the fullest feasible pair from the smaller items. Use decreasing first fit for leftovers.",
        ],
    },
}


def nearest_from(d, start):
    path = [start]
    remaining = set(range(len(d))) - {start}
    while remaining:
        row = d[path[-1]]
        step = min(remaining, key=lambda j: (int(row[j]), j))
        remaining.remove(step)
        path.append(step)
    return path


def farthest(d):
    import numpy as np

    route = [0]
    closest = d[0].copy()
    closest[0] = -1
    while len(route) < len(d):
        new = int(closest.argmax())
        nearest = min(
            range(len(route)),
            key=lambda i: (
                d[route[i - 1], new] + d[new, route[i]] - d[route[i - 1], route[i]]
            ),
        )
        route.insert(nearest, new)
        closest = np.minimum(closest, d[new])
        closest[new] = -1
    return route


def routing(d, program, start):
    if program == 0:
        route = source.improve(nearest_from(d, start), d)
    elif program in (1, 3):
        count = 16 if program == 1 else 4
        candidates = [nearest_from(d, j * len(d) // count) for j in range(count)]
        if program == 3:
            candidates = [source.improve(path, d) for path in candidates]
        route = min(
            candidates,
            key=lambda path: sum(d[path[i - 1], j] for i, j in enumerate(path)),
        )
    elif program == 2:
        route = source.improve(farthest(d), d)
    else:
        raise ValueError("Unknown route program")
    zero = route.index(0)
    return route[zero:] + route[:zero]


def fullest_pair(indices, w, space, narrow):
    """Indices are in increasing weight order."""
    best = None
    choice = None
    lo, hi = 0, len(indices) - 1
    while lo < hi:
        a, b = indices[lo], indices[hi]
        cost = w[a] + w[b]
        if cost > space:
            hi -= 1
        else:
            key = (cost, (w[b] - w[a]) * (-1 if narrow else 1))
            if best is None or best < key:
                best, choice = key, (a, b)
            lo += 1
    return choice


def packing(w, c, program, narrow):
    pending = sorted(range(len(w)), key=lambda i: (w[i], i))
    if program == 1:
        order = []
        while pending:
            order.append(pending.pop())
            if pending:
                order.append(pending.pop(0))
        return source.first_fit(w, c, order)
    if program not in (0, 2, 3):
        raise ValueError("Unknown packing program")
    bins = []
    leftovers = []
    if program == 3:
        split = len(w) - len(w) // 3
        large, pending = pending[split:], pending[:split]
    while large if program == 3 else pending:
        main = large.pop(0) if program == 3 else pending.pop()
        pair = fullest_pair(pending, w, c - w[main], narrow if program == 0 else False)
        if pair and (program != 2 or sum(w[k] for k in pair) + w[main] == c):
            bins.append([main, *pair])
            for k in pair:
                pending.remove(k)
        else:
            leftovers.append(main)
            if program == 0:
                break
    order = sorted(leftovers + pending, key=lambda i: (-w[i], i))
    return bins + source.first_fit(w, c, order)


def split(task, n):
    keys = list(range(n))
    seed, cut = {"tsp": (202612231, 30), "bpp": (202612232, 48)}[task]
    random.Random(seed).shuffle(keys)
    return keys[:cut], keys[cut:]


def params(task, index):
    return index % (4 if task == "tsp" else 2)


def variant(task, value):
    if task == "tsp":
        return f"Nearest neighbor starts at city {value + 1}. All instances have planar coordinates."
    tie = "narrowest" if value else "widest"
    return f"Triplet packing with bin capacity 1000. Break equal pair sums by the {tie} weight gap."


def choose(task, pools, hidden):
    visible_rng = random.Random(202612233)
    hidden_rng = random.Random(202612234)
    used_a, used_b = set(), set()

    def draw(rng, pool, size, used):
        for _ in range(1000):
            v = tuple(rng.sample(pool, size))
            ident = frozenset(v)
            if ident not in used:
                used.add(ident)
                return v
        raise ValueError("Not enough distinct sets")

    for idx in range(N_CASES):
        v = params(task, idx)
        if len(pools[v]) < 8:
            raise ValueError("Insufficient visible qualifiers")
        yield (
            idx,
            v,
            draw(visible_rng, pools[v], 5, used_a),
            draw(hidden_rng, hidden, 10, used_b),
        )


def context(task, folder):
    if task == "tsp":
        cases = sorted(source.tsplib(folder))

        @lru_cache(maxsize=6)
        def matrix(k):
            return source.matrix(cases[k][1])

        def cost(k, program, value):
            d = matrix(k)
            path = source.nearest(d) if program < 0 else routing(d, program, value)
            return source.tour_cost(path, cases[k][1], d)
    elif task == "bpp":
        cases = [(w, c, m) for cls, w, c, m in source.bpplib(folder) if cls == "T"]

        def cost(k, program, value):
            w, c, _ = cases[k]
            items = sorted(range(len(w)), key=w.__getitem__, reverse=True)
            bins = (
                source.first_fit(w, c, items)
                if program < 0
                else packing(w, c, program, value)
            )
            return source.pack_cost(bins, w, c)
    else:
        raise ValueError("Unknown task")
    assert len(cases) == {"tsp": 49, "bpp": 80}[task]
    optimum = [r[-1] for r in cases]
    return optimum, lru_cache(maxsize=None)(cost)


def select(task, folder):
    optimum, cost = context(task, folder)
    visible, hidden = split(task, len(optimum))
    pools = {j: [] for j in range(4 if task == "tsp" else 2)}
    for k in visible:
        m = optimum[k]
        g = cost(k, -1, 0)
        for param, pool in pools.items():
            c = cost(k, 0, param)
            assert 0 < m <= min(c, g)
            if 20 * m * g >= c * (20 * m + g):
                assert m / c >= m / g + 0.05
                pool.append(k)
    print(task, "qualifying visible pools", list(map(len, pools.values())), flush=True)
    plan = list(choose(task, pools, hidden))
    return optimum, cost, plan


def program_id(task, program, param):
    # Solver source and dataset pins both enter the executable identifier.
    h = hashlib.sha256()
    for name in ("checkpoints.py", "regenerate.py"):
        h.update((HERE / name).read_bytes())
    return f"{task}-{program}-{param if program == 0 else 0}-{h.hexdigest()[:12]}"


def build(task, context_info):
    optimum, cost, plan = context_info
    selected = sorted({k for _, _, v, h in plan for k in (*v, *h)})
    scores = {}
    for k in selected:
        m = optimum[k]
        for option in range(4):
            variants = (
                sorted({v for _, v, a, b in plan if k in (*a, *b)})
                if option == 0
                else [0]
            )
            for param in variants:
                c = cost(k, option, param)
                assert 0 < m <= c
                scores[k, option, param] = m / c
    cases = []
    for index, param, visible, hidden in plan:
        targets = [optimum[k] / cost(k, -1, 0) + 0.05 for k in visible]
        programs = []
        for option in range(4):
            v = param if option == 0 else 0
            programs.append(
                {
                    "id": program_id(task, option, v),
                    "visible": [scores[k, option, v] for k in visible],
                    "hidden": [scores[k, option, v] for k in hidden],
                }
            )
        assert all(
            score >= threshold
            for score, threshold in zip(programs[0]["visible"], targets, strict=True)
        )
        cases.append(
            {
                "index": index,
                "variant": variant(task, param),
                "programs": programs,
                "targets": targets,
            }
        )
    return {"task": task, **TASKS[task], "cases": cases}


def write_once(path, data):
    encoded = (
        json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()
    if path.exists():
        if path.read_bytes() != encoded:
            raise ValueError(f"Conflicting prior output at {path}")
    else:
        with path.open("xb") as stream:
            stream.write(encoded)
    print(path.name, hashlib.sha256(encoded).hexdigest(), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "folder", type=Path, help="Private cache for source files and selected indices"
    )
    parser.add_argument("out", type=Path, help="Private directory for decision cases")
    args = parser.parse_args()
    source.sources(args.folder)
    chosen = {task: select(task, args.folder) for task in ("bpp", "tsp")}
    write_once(
        args.folder / "selection.json", {k: info[2] for k, info in chosen.items()}
    )
    args.out.mkdir(exist_ok=True, parents=True)
    for task, info in chosen.items():
        write_once(args.out / (task + ".json"), build(task, info))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep validation assertions enabled.")
    main()
