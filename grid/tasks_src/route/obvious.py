"""Individual trips, an angular sweep and the parallel Clarke-Wright savings heuristic."""
import json
import math
from itertools import combinations
from pathlib import Path

MEMBERS = ("single", "sweep", "savings", "nearest")


def fits(instance, depot, route, customers):
    load, clock, here = 0, 0, depot
    for key in route:
        c = customers[key]
        point = (c["x"], c["y"])
        clock = max(clock + int(math.hypot(here[0] - point[0], here[1] - point[1]) + .5), c["window"][0])
        if clock > c["window"][1]:
            return False
        clock += c["service"]
        load += c["demand"]
        here = point
    back = int(math.hypot(here[0] - depot[0], here[1] - depot[1]) + .5)
    return load <= instance["capacity"] and clock + back <= instance["close"]


def savings(instance, depot, customers):
    points = {key: (c["x"], c["y"]) for key, c in customers.items()}

    def dist(a, b):
        return int(math.hypot(a[0] - b[0], a[1] - b[1]) + .5)

    radii = {key: dist(point, depot) for key, point in points.items()}
    merges = sorted((dist(points[a], points[b]) - radii[a] - radii[b], a, b)
                    for a, b in combinations(customers, 2))
    routes = {key: [key] for key in customers}
    for change, a, b in merges:
        if change >= 0:
            break
        left, right = routes[a], routes[b]
        if left is right or a not in (left[0], left[-1]) or b not in (right[0], right[-1]):
            continue
        merged = (left if left[-1] == a else left[::-1]) + (right if right[0] == b else right[::-1])
        for route in (merged, merged[::-1]):
            if fits(instance, depot, route, customers):
                for k in route:
                    routes[k] = route
                break
    return [route for k, route in routes.items() if k == route[0]]


def solve(instance, member):
    depot = (instance["depot"]["x"], instance["depot"]["y"])
    customers = {c["id"]: c for c in instance["customers"]}
    if member == "single":
        return [[key] for key in customers]
    if member == "nearest":
        routes = []
        left = set(customers)
        while left:
            route, here = [], depot
            while left:
                def rank(key):
                    c = customers[key]
                    return int(math.hypot(here[0] - c["x"], here[1] - c["y"]) + .5), key
                for key in sorted(left, key=rank):
                    if fits(instance, depot, route + [key], customers):
                        route.append(key)
                        left.remove(key)
                        here = customers[key]["x"], customers[key]["y"]
                        break
                else:
                    break
            if not route:
                raise ValueError("no feasible first stop")
            routes.append(route)
        return routes
    if member == "savings":
        return savings(instance, depot, customers)
    order = sorted(customers, key=lambda k: math.atan2(customers[k]["y"] - depot[1], customers[k]["x"] - depot[0]))
    routes, current = [], []
    for key in order:
        trial = sorted(current + [key], key=lambda k: customers[k]["window"][0])
        if fits(instance, depot, trial, customers):
            current = trial
        else:
            routes.append(current)
            current = [key]
    return routes + [current]


def run(member, argv):
    instance = json.loads(Path(argv[0]).read_bytes())
    Path(argv[1]).write_text(json.dumps({"routes": solve(instance, member)}))
