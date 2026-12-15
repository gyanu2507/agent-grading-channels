"""Enumerate feasible delivery routes and solve restricted set partitioning models."""
import argparse
import random
import sys
import time
from array import array
from pathlib import Path

START = time.monotonic()
sys.path.insert(0, str(Path(__file__).parent))
from common import distance, load, write  # noqa: E402
import greedy  # noqa: E402


def polish(instance, depot, customers, warm, deadline, rng):
    """Reassign stops between neighboring trips before solving the full model."""
    from itertools import product

    coords = {k: (c["x"], c["y"]) for k, c in customers.items()}
    coords[0] = depot
    lengths = {a: {b: distance(p, q) for b, q in coords.items()} for a, p in coords.items()}

    def cost(route):
        clock = weight = total = here = 0
        for k in route:
            c = customers[k]
            weight += c["demand"]
            travel = lengths[here][k]
            clock = max(clock + travel, c["window"][0])
            if clock > c["window"][1] or weight > instance["capacity"]:
                return float("inf")
            clock += c["service"]
            total += travel
            here = k
        back = lengths[here][0]
        return total + back if clock + back <= instance["close"] else float("inf")

    routes = [list(r) for r in warm]
    costs = [cost(r) for r in routes]
    seen = set()
    while time.monotonic() < deadline:
        improved = False
        order = [i for i, route in enumerate(routes) if route]
        rng.shuffle(order)
        for i in order:
            if time.monotonic() >= deadline:
                return [r for r in routes if r]
            if not routes[i]:
                continue
            neighbors = sorted((lengths[routes[i][0]][routes[j][0]], j)
                               for j in order if i != j and routes[j])
            for _, j in neighbors:
                if not routes[i]:
                    break
                pair = frozenset(routes[i] + routes[j])
                if pair in seen:
                    continue
                seen.add(pair)
                groups = {}
                for k in sorted(pair):
                    groups.setdefault(customers[k]["window"][0], []).append(k)
                options = []
                for _, group in sorted(groups.items()):
                    a, b = group if len(group) == 2 else (group[0], 0)
                    options.append(((a, b), (b, a)))
                for split in product(options[0][:1], *options[1:]):
                    left = [a for a, b in split if a]
                    right = [b for a, b in split if b]
                    x, y = cost(left), cost(right)
                    if x + y < costs[i] + costs[j]:
                        routes[i], routes[j] = left, right
                        costs[i], costs[j] = x, y
                        improved = True
        if not improved:
            break
    return [r for r in routes if r]


def enumerate_routes(instance, depot, customers, deadline):
    """Store complete feasible paths in a compact table with zero as padding."""
    import numpy as np

    keys = sorted(customers)
    points = [depot] + [(customers[k]["x"], customers[k]["y"]) for k in keys]
    matrix = [[distance(a, b) for b in points] for a in points]
    service = [0] + [customers[k]["service"] for k in keys]
    demand = [0] + [customers[k]["demand"] for k in keys]
    lo = [0] + [customers[k]["window"][0] for k in keys]
    hi = [0] + [customers[k]["window"][1] for k in keys]
    width = len(set(lo[1:]))
    capacity = instance["capacity"]
    edge = [[(j, row[j]) for j in range(1, len(points)) if (not i or lo[j] > lo[i])
             and lo[i] + service[i] + row[j] <= hi[j]]
            for i, row in enumerate(matrix)]
    data = array("i")
    ends = []
    padding = [(0,) * (width - i) for i in range(width + 1)]

    def extend(i, path, cost, clock, weight):
        if len(data) % 16384 == 0 and time.monotonic() >= deadline:
            raise TimeoutError
        data.extend(path + padding[len(path)] + (cost + matrix[i][0],))
        for j, travel in edge[i]:
            if weight + demand[j] > capacity or clock + travel > hi[j]:
                continue
            finish = max(lo[j], clock + travel) + service[j]
            if finish + matrix[j][0] <= instance["close"]:
                extend(j, path + (j,), cost + travel, finish, weight + demand[j])

    for j, travel in edge[0]:
        if demand[j] > capacity or max(lo[j], travel) + service[j] + travel > instance["close"]:
            raise ValueError("infeasible individual trip")
        extend(j, (j,), travel, max(lo[j], travel) + service[j], demand[j])
        ends.append(len(data) // (width + 1))
    table = np.frombuffer(data, dtype=np.int32).reshape(-1, width + 1)
    return table[:, :-1], table[:, -1], ends


def price(table, values, ends, deadline, rng):
    """Use a linear relaxation to locate inexpensive columns for the integer model."""
    import numpy as np
    from ortools.linear_solver import pywraplp

    model = pywraplp.Solver.CreateSolver("GLOP")
    rows = [None] + [model.RowConstraint(1, 1, "") for _ in ends]
    objective = model.Objective()
    variables = {}
    active = []
    starts = np.array([0] + ends[:-1])
    pending = starts.tolist()
    costs = values.astype(float)
    best = costs
    for _ in range(150):
        rng.shuffle(pending)
        for raw in pending:
            j = int(raw)
            if j in variables:
                continue
            x = model.NumVar(0, model.infinity(), "")
            variables[j] = x
            for k in table[j]:
                if k:
                    rows[k].SetCoefficient(x, 1)
            objective.SetCoefficient(x, costs[j])
        remaining = deadline - time.monotonic()
        if remaining < .1:
            break
        model.SetTimeLimit(int(1000 * remaining))
        if model.Solve() != model.OPTIMAL:
            break
        active = [j for j, x in variables.items() if x.solution_value() > 1e-7]
        dual = np.array([0.] + [r.dual_value() for r in rows[1:]])
        best = costs.copy()
        for ids in table.T:
            best -= dual[ids]
        if best.min() > -1e-5:
            break
        low = np.minimum.reduceat(best, starts)
        winners = [a + int(best[a:b].argmin()) for a, b, minimum in zip(starts, ends, low)
                   if minimum < -1e-5]
        count = min(len(ends), len(costs)-1)
        top = np.argpartition(best, count)[:count]
        pending = winners + [int(i) for i in top if best[i] < -1e-5]
    return best, active


def combine(customers, pool, warm, deadline):
    from ortools.linear_solver import pywraplp

    model = pywraplp.Solver.CreateSolver("SCIP")
    model.SetNumThreads(1)
    constraints = {k: model.RowConstraint(1, 1, "") for k in customers}
    objective = model.Objective()
    columns = []
    hint = {frozenset(route) for route in warm}
    for i, (stops, (cost, route)) in enumerate(pool.items()):
        if i % 128 == 0 and time.monotonic() >= deadline:
            return warm
        x = model.BoolVar("")
        for key in route:
            constraints[key].SetCoefficient(x, 1)
        objective.SetCoefficient(x, cost)
        columns.append((x, route, int(stops in hint)))
    model.SetHint([x for x, _, _ in columns], [v for _, _, v in columns])
    objective.SetMinimization()
    remaining = deadline - time.monotonic()
    if remaining < .25:
        return warm
    model.SetTimeLimit(int(1000 * remaining))
    status = model.Solve()
    if status not in (model.OPTIMAL, model.FEASIBLE):
        return warm
    return [list(route) for x, route, _ in columns if x.solution_value() > .5]


def solve(instance, depot, customers, warm, seconds, seed):
    import numpy as np

    keys = sorted(customers)
    coords = {k: (c["x"], c["y"]) for k, c in customers.items()}

    def route_cost(route):
        points = [depot] + [coords[k] for k in route] + [depot]
        return sum(distance(a, b) for a, b in zip(points, points[1:]))

    rng = random.Random(seed)
    warm = polish(instance, depot, customers, warm, START + seconds, rng)
    try:
        table, values, ends = enumerate_routes(instance, depot, customers, START + seconds)
    except TimeoutError:
        return warm
    reduced, active = price(table, values, ends, START + seconds * .48, rng)
    if time.monotonic() >= START + seconds - .25:
        return warm
    size = min(9 * len(keys), len(table) - 1)
    order = np.argpartition(reduced, size)[:size].tolist()
    order.extend([0] + ends[:-1])
    order.extend(active)
    rng.shuffle(order)
    pool = {frozenset(r): (route_cost(r), r) for r in warm}
    for j in order:
        route = tuple(keys[i-1] for i in table[j] if i)
        pool[frozenset(route)] = int(values[j]), route
    return combine(customers, pool, warm, START + seconds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("instance")
    parser.add_argument("out")
    parser.add_argument("--seconds", type=float, default=18)
    parser.add_argument("--seed", type=int, default=734)
    args = parser.parse_args()
    inst, depot, customers = load(args.instance)
    base = greedy.solve(inst, depot, customers)
    write(args.out, base)
    routes = solve(inst, depot, customers, base, args.seconds, args.seed)
    write(args.out, routes)
