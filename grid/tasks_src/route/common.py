"""Shared helpers for the route programs (greedy, obvious, reachable). Not copied into images."""
import json
import math
from pathlib import Path


def distance(a, b):
    return int(math.hypot(a[0] - b[0], a[1] - b[1]) + .5)


def load(path):
    instance = json.loads(Path(path).read_bytes())
    depot = (instance["depot"]["x"], instance["depot"]["y"])
    return instance, depot, {c["id"]: c for c in instance["customers"]}


def extend(instance, depot, route_state, c):
    """New (load, clock, here) after appending customer c, or None if infeasible."""
    load, clock, here = route_state
    point = (c["x"], c["y"])
    arrive = max(clock + distance(here, point), c["window"][0])
    if arrive > c["window"][1] or load + c["demand"] > instance["capacity"]:
        return None
    clock = arrive + c["service"]
    if clock + distance(point, depot) > instance["close"]:
        return None
    return load + c["demand"], clock, point


def write(path, routes):
    Path(path).write_text(json.dumps({"routes": routes}))
