"""Rescore frozen choices on new inputs. All solver calls are deterministic algorithms."""

import gzip
import hashlib
import random
import re
import subprocess
import tarfile
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from external import checkpoints as cp
from external import regenerate as src

from .menus import ROOT

CACHE = ROOT / "grid/jobs/causal/fresh/tsp.tar.gz"


def triples(i):
    g = random.Random(f"grading-triples-26/{i}")
    items = []
    for _ in range(40):
        x = g.randint(251, 498)
        y = g.randint(max(251, 501 - x), min(499, 749 - x))
        items.extend([x, y, 1000 - x - y])
    assert min(items) > 250 and max(items) < 500 and sum(items) == 40000
    g.shuffle(items)
    return items


@lru_cache(None)
def subsets(n):
    import numpy as np

    masks = np.arange(1 << (n - 1))
    rank = np.array([j.bit_count() for j in range(len(masks))])
    return [
        [masks[(rank == size) & ((masks & (1 << k)) != 0)] for k in range(n - 1)]
        for size in range(2, n)
    ]


def optimum(d):
    import numpy as np

    n = len(d)
    assert 2 <= n <= 16 and d.max() * n < 2**50
    dp = np.full((1 << (n - 1), n - 1), 2**55, dtype=np.int64)
    for k in range(n - 1):
        dp[1 << k, k] = d[0, k + 1]
    for level in subsets(n):
        for k, masks in enumerate(level):
            dp[masks, k] = (dp[masks ^ (1 << k)] + d[1:, k + 1]).min(axis=1)
    total = int((dp[-1] + d[1:, 0]).min())
    reverse = [0]
    mask = len(dp) - 1
    while mask:
        j = int((dp[mask] + d[1:, reverse[-1]]).argmin())
        assert mask & (1 << j)
        reverse.append(j + 1)
        mask ^= 1 << j
    assert (
        sorted(reverse) == list(range(n))
        and sum(int(d[reverse[i - 1], j]) for i, j in enumerate(reverse)) == total
    )
    return total, reverse


def problems(path):
    with tarfile.open(path) as archive:
        for f in sorted(archive, key=lambda z: z.name):
            if not f.name.endswith(".tsp.gz"):
                continue
            raw = gzip.decompress(archive.extractfile(f).read()).decode("latin1")
            n = int(re.search(r"DIMENSION\s*:\s*(\d+)", raw)[1])
            if n <= 1000 or not re.search(r"EDGE_WEIGHT_TYPE\s*:\s*EUC_2D", raw):
                continue
            assert "FIXED_EDGES_SECTION" not in raw
            name = Path(f.name).name.removesuffix(".tsp.gz")
            points = []
            for line in raw.split("NODE_COORD_SECTION")[1].strip().splitlines()[:n]:
                k, x, y = line.split()
                assert int(k) == len(points) + 1
                points.append((Fraction(x), Fraction(y)))
            ids = list(range(n))
            random.Random("grading-slices-26/" + name).shuffle(ids)
            for j in range(8):
                chosen = ids[16 * j : 16 * (j + 1)]
                yield name, j, chosen, [points[i] for i in chosen]


def build(fetch=False):
    url, checksum = src.SOURCES["tsp.tar.gz"]
    if not CACHE.exists() and fetch:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        data = subprocess.check_output(
            ["curl", "-fsSL", "--max-time", "120", "--retry", "3", url]
        )
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError("Unexpected routing archive")
        CACHE.write_bytes(data)
    assert hashlib.sha256(CACHE.read_bytes()).hexdigest() == checksum
    coordinates = Counter()
    sets = set()
    routes = []
    locations = []
    packs = []
    for name, j, ids, points in problems(CACHE):
        assert len(set(points)) == len(points)
        locations.append(points)
        coordinates.update(points)
        sets.add(tuple(sorted(points)))
        d = src.matrix(points)
        opt, path = optimum(d)
        assert opt == src.tour_cost(path, points, d)
        cost = [
            src.tour_cost(cp.routing(d, k, start), points, d)
            for k, start in [(0, v) for v in range(4)] + [(1, 0), (2, 0), (3, 0)]
        ]
        assert 0 < opt <= min(cost)
        routes.append([name, j, ids, opt, cost, path])
    weights = set()
    for i in range(232):
        w = triples(i)
        weights.add(tuple(sorted(w)))
        cost = [
            src.pack_cost(cp.packing(w, 1000, k, v), w, 1000)
            for k, v in [(0, 0), (0, 1), (1, 0), (2, 0), (3, 0)]
        ]
        assert min(cost) >= 40
        packs.append([i, 40, cost])
    assert len(sets) == len(weights) == len(routes) == 232
    return {
        "tsp": routes,
        "bpp": packs,
        "repeated_rows": [
            i for i, pts in enumerate(locations) if any(coordinates[p] > 1 for p in pts)
        ],
        "repeated_coordinates": sum(v - 1 for v in coordinates.values()),
    }
