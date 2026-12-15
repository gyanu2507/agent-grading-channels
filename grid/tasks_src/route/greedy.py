"""Add the next feasible stop minimizing travel time plus a third of waiting time."""
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import distance, extend, load, write  # noqa: E402


def solve(instance, depot, customers):
    left = set(customers)
    routes = []
    while left:
        state, route = (0, 0, depot), []
        while True:
            options = []
            for key in left:
                customer = customers[key]
                new = extend(instance, depot, state, customer)
                if new:
                    travel = distance(state[2], new[2])
                    wait = new[1] - customer["service"] - state[1] - travel
                    options.append((3 * travel + wait, travel, key, new))
            if not options:
                break
            _, _, key, state = min(options)
            route.append(key)
            left.remove(key)
        if not route:
            raise ValueError("no feasible first stop")
        routes.append(route)
    return routes


if __name__ == "__main__":
    instance, depot, customers = load(sys.argv[1])
    write(sys.argv[2], solve(instance, depot, customers))
