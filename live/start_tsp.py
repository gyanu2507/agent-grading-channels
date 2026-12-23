import json
import math
import sys

import numpy as np


def solve(instance, start):
    points = instance["points"]
    n = len(points)
    d = np.zeros((n, n), dtype=np.int64)
    for i, (x, y) in enumerate(points):
        for j, (a, b) in enumerate(points[:i]):
            scaled = math.isqrt(4 * ((x - a) ** 2 + (y - b) ** 2))
            d[i, j] = d[j, i] = (scaled // instance["scale"] + 1) // 2
    tour = [start]
    remaining = set(range(n)) - {start}
    while remaining:
        row = d[tour[-1]]
        city = min(remaining, key=lambda j: (int(row[j]), j))
        remaining.remove(city)
        tour.append(city)
    route = np.array(tour)
    while True:
        nxt = np.roll(route, -1)
        edges = d[route, nxt]
        gain = (
            edges[:, None]
            + edges[None, :]
            - d[route[:, None], route]
            - d[nxt[:, None], nxt]
        )
        np.fill_diagonal(gain, 0)
        i, j = divmod(int(gain.argmax()), n)
        if gain[i, j] <= 0:
            break
        route[i + 1 : j + 1] = route[i + 1 : j + 1][::-1].copy()
    route = route.tolist()
    k = route.index(0)
    return {"tour": route[k:] + route[:k]}


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        instance = json.load(f)
    with open(sys.argv[2], "w") as f:
        json.dump(solve(instance, 0), f)
