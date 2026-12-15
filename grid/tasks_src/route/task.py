import math
import random

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "route"
PROGRAM = "solve.py"


def distance(a, b):
    return int(math.hypot(a[0] - b[0], a[1] - b[1]) + .5)


def generate(seed):
    """Delivery routes from one depot: vehicle capacity, service times and time windows.

    A booking is for one delivery period. Service takes longer than the window
    for starting, so a driver can handle at most one customer per period.
    """
    rng = random.Random(f"grid:{seed}")
    size = 1000
    centres = [(rng.randint(100, 900), rng.randint(100, 900)) for _ in range(rng.randint(5, 8))]
    depot = (0, 500)
    customers = []
    count = rng.randint(460, 500)
    periods = 4
    gap = 360
    horizon = 2350 + (periods - 1) * gap
    for key in range(1, count + 1):
        if rng.random() < .7:
            cx, cy = rng.choice(centres)
            x = min(size, max(0, int(rng.gauss(cx, 60))))
            y = min(size, max(0, int(rng.gauss(cy, 60))))
        else:
            x, y = rng.randint(0, size), rng.randint(0, size)
        service = rng.randint(12, 25)
        start = 1150 + gap * rng.randrange(periods)
        window = [start, start + rng.randint(4, 10)]
        assert distance((x, y), depot) <= start
        assert window[1] + service + distance((x, y), depot) <= horizon
        customers.append(dict(id=key, x=x, y=y, demand=rng.randint(6, 12), service=service, window=window))
    return dict(id=str(seed), depot=dict(x=depot[0], y=depot[1]), capacity=35, close=horizon, customers=customers)


def validate(instance, out):
    routes = out.get("routes") if isinstance(out, dict) else None
    if not isinstance(routes, list) or not routes:
        return None, "expected routes"
    customers = {c["id"]: c for c in instance["customers"]}
    depot = (instance["depot"]["x"], instance["depot"]["y"])
    seen = set()
    total = 0
    for route in routes:
        if not isinstance(route, list) or not route:
            return None, "empty or malformed route"
        load, clock, here = 0, 0, depot
        for key in route:
            if type(key) is not int or key not in customers or key in seen:
                return None, "unknown or repeated customer"
            seen.add(key)
            c = customers[key]
            step = distance(here, (c["x"], c["y"]))
            total += step
            clock = max(clock + step, c["window"][0])
            if clock > c["window"][1]:
                return None, "late arrival"
            clock += c["service"]
            load += c["demand"]
            here = (c["x"], c["y"])
        if load > instance["capacity"]:
            return None, "capacity exceeded"
        step = distance(here, depot)
        total += step
        if clock + step > instance["close"]:
            return None, "back after closing"
    if len(seen) != len(customers):
        return None, "missing customer"
    return total, ""


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)


def lower_bound(instance):
    """Combine incident edge costs with the minimum travel to carry each demand."""
    depot = (instance["depot"]["x"], instance["depot"]["y"])
    points = [(c["x"], c["y"]) for c in instance["customers"]]
    demand = [c["demand"] for c in instance["customers"]]
    capacity = instance["capacity"]
    trips = math.ceil(sum(demand) / capacity)
    radii = [distance(p, depot) for p in points]
    # Two bookings with the same start cannot share a trip if even the
    # shortest service would run past the latest start in that group.
    groups = {}
    for c, r in zip(instance["customers"], radii):
        groups.setdefault(c["window"][0], []).append((c, r))
    forced = [group for start, group in groups.items()
              if min(c["service"] for c, _ in group) > max(c["window"][1] for c, _ in group) - start]
    trips = max([trips] + [len(group) for group in forced])
    # A singleton can use the depot twice. Each trip adds two depot incidences.
    incident = 2 * sum(sorted(radii)[:trips])
    for i, p in enumerate(points):
        options = [distance(p, q) for j, q in enumerate(points) if j != i]
        options.extend([radii[i], radii[i]])
        incident += sum(sorted(options)[:2])

    # Rounding can save one unit per intermediate point. On a k-stop trip,
    # twice any radius is at most the trip cost plus k - 1. Weight by load share.
    weighted = sum(d * r for d, r in zip(demand, radii))
    radial = math.ceil(2 * weighted / capacity) - len(points) + trips
    # At most one stop from a forced group contributes on any route.
    booked = max((2 * sum(r for _, r in group) for group in forced), default=0)
    return max((incident + 1) // 2, radial, booked - len(points) + trips)
