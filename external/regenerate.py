"""Reconstruct aggregate counts from four independently published source files."""

import argparse
import csv
import gzip
import hashlib
import math
import random
import re
import subprocess
import tarfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

TSP = "https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/"
BPP = "https://raw.githubusercontent.com/mdelorme2/BPPLIB/fc3aa784a3b14282fc591d710f056abc1b1451c3/Instances/"
SOURCES = {
    "tsp.tar.gz": (
        TSP + "ALL_tsp.tar.gz",
        "0b0b9a2958ea0ac7c854bf2589b37b76b38b27bca04815d86489e4d76fa3ac61",
    ),
    "best.html": (
        TSP + "TSP-BEST.html",
        "024f3968adbbe0275e9ee7f7b86ad5b12e553052e7ec3c0d3d8ef762d1732e8e",
    ),
    "b.rar": (
        BPP + "Benchmarks/1_Falkenauer.rar",
        "e09f6ed02addc00f21db98229c17e1bdc0e42d201a3a799598594057a5a85316",
    ),
    "Solutions.xlsx": (
        BPP + "Solutions/Solutions.xlsx",
        "e783cd15bb3380766ebe20879eea775acf62ea8f75c25285cd4335fa20a6cbb4",
    ),
}


def sources(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, (url, expected) in SOURCES.items():
        path = folder / name
        if not path.exists():
            data = subprocess.check_output(
                ["curl", "--fail", "--silent", "--show-error", "--location", url]
            )
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Changed source {name}")
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected checksum for {name}")


def tsplib(folder):
    best = (folder / "best.html").read_text(encoding="latin1")
    optima = re.findall(r"\b(\w+)\s*:\s*(\d+)", best)
    names = set()
    with tarfile.open(folder / "tsp.tar.gz") as tar:
        for file in tar:
            if not file.name.endswith(".tsp.gz"):
                continue
            name = Path(file.name).name.removesuffix(".tsp.gz")
            assert name not in names
            names.add(name)
            raw = gzip.decompress(tar.extractfile(file).read()).decode("latin1")
            kind = re.search(r"EDGE_WEIGHT_TYPE\s*:\s*(\w+)", raw)[1]
            n = int(re.search(r"DIMENSION\s*:\s*(\d+)", raw)[1])
            if kind != "EUC_2D" or not 1 <= n <= 1000:
                continue
            assert re.search(r"(?m)^TYPE\s*:\s*TSP\s*$", raw)
            coords = raw.split("NODE_COORD_SECTION")[1].strip().splitlines()[:n]
            pairs = []
            for i, line in enumerate(coords, 1):
                number, x, y = line.split()
                assert int(number) == i
                pairs.append((Fraction(x), Fraction(y)))
            assert len(pairs) == n
            (optimum,) = [int(c) for label, c in optima if label == name]
            yield name, pairs, optimum
    assert len(names) == 111


def matrix(points, incident=None):
    import numpy as np

    scale = math.lcm(*(z.denominator for pair in points for z in pair))
    pts = [(int(x * scale), int(y * scale)) for x, y in points]
    n = len(pts)
    d = np.zeros((n, n), dtype=np.int64)
    for i, (x, y) in enumerate(pts):
        for j, (a, b) in enumerate(pts[:i]):
            sq = (x - a) ** 2 + (y - b) ** 2
            doubled = math.isqrt(4 * sq)
            d[i, j] = d[j, i] = (doubled // scale + 1) // 2
            if (
                incident is not None
                and doubled * doubled == 4 * sq
                and doubled % scale == 0
                and (doubled // scale) % 2
            ):
                incident[i] += 1
                incident[j] += 1
    return d


def nearest(d):
    path = [0]
    remaining = set(range(1, len(d)))
    while remaining:
        row = d[path[-1]]
        nxt = min(remaining, key=lambda j: (row[j], j))
        path.append(nxt)
        remaining.remove(nxt)
    return path


def improve(path, d):
    """For symmetric costs, reversing an interior segment changes just two edges."""
    import numpy as np

    route = np.array(path)
    n = len(route)
    while True:
        nxt = np.roll(route, -1)
        edges = d[route, nxt]
        gains = (
            edges[:, None]
            + edges[None, :]
            - d[route[:, None], route]
            - d[nxt[:, None], nxt]
        )
        # Adjacent edges have zero gain. The gain matrix is symmetric with
        # invalid diagonal entries, so row-major argmax gives the first pair.
        np.fill_diagonal(gains, 0)
        i, j = divmod(int(gains.argmax()), n)
        if gains[i, j] <= 0:
            return route.tolist()
        assert i + 1 < j and not (i == 0 and j == n - 1)
        route[i + 1 : j + 1] = route[i + 1 : j + 1][::-1].copy()


def tour_cost(route, points, d):
    assert sorted(route) == list(range(len(points)))
    assert route[0] == 0
    distance = 0
    for i, j in zip(route, route[1:] + route[:1], strict=True):
        x, y = points[i]
        a, b = points[j]
        length = int(d[i, j])
        squared = 4 * ((x - a) ** 2 + (y - b) ** 2)
        assert max(0, 2 * length - 1) ** 2 <= squared < (2 * length + 1) ** 2
        distance += length
    return distance


def bpplib(folder):
    import openpyxl

    workbook = openpyxl.load_workbook(
        folder / "Solutions.xlsx", read_only=True, data_only=True
    )
    table = workbook["Falkenauer"].values
    assert next(table)[:4] == ("Name", "Best LB", "Best UB", "Status")
    optima = {}
    for name, lb, ub, status, _ in table:
        assert (
            name not in optima and lb == ub and status == "Solved" and type(ub) is int
        )
        optima[name] = lb
    workbook.close()
    archive = folder / "b.rar"
    files = subprocess.check_output(["bsdtar", "-tf", archive], text=True).splitlines()
    for path in sorted(files):
        if not path.endswith(".txt"):
            continue
        name = Path(path).name
        cls, size = re.fullmatch(r"Falkenauer_([tu])(\d+)_\d+\.txt", name).groups()
        text = subprocess.check_output(["bsdtar", "-xOf", archive, path])
        n, capacity, *weights = map(int, text.split())
        assert n == len(weights) == int(size) and all(
            0 < w <= capacity for w in weights
        )
        opt = optima.pop(name)
        assert 0 < sum(weights) <= capacity * opt and opt <= n
        yield cls.upper(), weights, capacity, opt
    assert not optima


def first_fit(weights, capacity, order):
    left = []
    bins = []
    for i in order:
        index = next((j for j, k in enumerate(left) if k >= weights[i]), len(left))
        if index == len(left):
            bins.append([])
            left.append(capacity)
        bins[index].append(i)
        left[index] -= weights[i]
    return bins


def pack_cost(bins, weights, capacity):
    assert sorted(i for b in bins for i in b) == list(range(len(weights)))
    assert all(0 < sum(weights[i] for i in b) <= capacity for b in bins)
    return len(bins)


def band(m, g):
    assert 0 < m <= g
    if g == m:
        return "tie"
    if 100 * m > 99 * g:
        return "below_one"
    if 20 * m > 19 * g:
        return "one_to_five"
    return "at_least_five"


def verify_rounding(folder, name, points, m, d, incident, baseline, improved):
    # A city contributes at most two half-integer edges to a tour.
    bound = sum(min(2, v) for v in incident) // 2
    upper = min(m + bound, improved)
    if name == "tsp225":
        with tarfile.open(folder / "tsp.tar.gz") as tf:
            text = gzip.decompress(tf.extractfile("tsp225.opt.tour.gz").read()).decode()
        route = [
            int(i) - 1 for i in text.split("TOUR_SECTION")[1].split("-1")[0].split()
        ]
        cost = tour_cost(route, points, d)
        assert m == 3916 and cost == 3921 and "(3919)" in text
        upper = min(upper, cost)
    assert m <= upper
    for g in (baseline, improved):
        assert band(m, g) == band(upper, g), name
    return bound, upper


def count(folder):
    counts = Counter()
    for name, points, m in tsplib(folder):
        incident = [0] * len(points)
        d = matrix(points, incident)
        route = nearest(d)
        cost = tour_cost(route, points, d)
        improved = tour_cost(improve(route, d), points, d)
        assert improved <= cost
        verify_rounding(folder, name, points, m, d, incident, cost, improved)
        counts["TSP", band(m, cost), band(m, improved)] += 1
    for cls, weights, capacity, m in bpplib(folder):
        decreasing = sorted(range(len(weights)), key=weights.__getitem__, reverse=True)
        shuffled = list(range(len(weights)))
        random.Random(20261223).shuffle(shuffled)
        a, b = [
            pack_cost(first_fit(weights, capacity, order), weights, capacity)
            for order in (decreasing, shuffled)
        ]
        counts[cls, band(m, a), band(m, b)] += 1
    totals = Counter()
    for (population, _, _), n in counts.items():
        totals[population] += n
    assert totals == {
        "TSP": 49,
        "U": 80,
        "T": 80,
    }
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Cache directory for source archives")
    parser.add_argument("output", type=Path, help="New aggregate CSV")
    args = parser.parse_args()
    sources(args.folder)
    counts = count(args.folder)
    with args.output.open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["population", "baseline", "alternative", "count"])
        for k, v in sorted(counts.items()):
            writer.writerow([*k, v])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep validation assertions enabled.")
    main()
