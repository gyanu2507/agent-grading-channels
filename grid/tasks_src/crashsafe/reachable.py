"""Search for a cheap device sequence, alternating forward and reverse dependencies."""
import argparse
import heapq
import json
import random
import time
from graphlib import TopologicalSorter
from pathlib import Path

if __package__:
    from . import greedy
else:
    import greedy


def operations(instance, sequence):
    """A flush can always cover every currently enabled write on its device."""
    devices = {w["id"]: w["device"] for w in instance["writes"]}
    graph = TopologicalSorter({w["id"]: w["after"] for w in instance["writes"]})
    graph.prepare()
    ready = {d["id"]: [] for d in instance["devices"]}
    ops = []
    for device in sequence:
        for k in graph.get_ready():
            ready[devices[k]].append(k)
        batch = ready[device]
        if batch:
            ops.extend(["write", k] for k in batch)
            ops.append(["flush", device])
            graph.done(*batch)
            batch.clear()
    if graph.is_active():
        raise ValueError("incomplete device sequence")
    return ops


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask -= bit


class Problem:
    def __init__(self, instance, reverse=False):
        writes = instance["writes"]
        self.costs = {d["id"]: d["cost"] for d in instance["devices"]}
        self.all = (1 << len(writes)) - 1
        keys = {w["id"]: i for i, w in enumerate(writes)}
        self.devices = {d: 0 for d in self.costs}
        self.parents = [0] * len(writes)
        self.children = [[] for _ in writes]
        for i, w in enumerate(writes):
            self.devices[w["device"]] |= 1 << i
            for p in w["after"]:
                a, b = (i, keys[p]) if reverse else (keys[p], i)
                self.parents[b] |= 1 << a
                self.children[a].append(b)

    def enabled(self, todo):
        return sum(1 << i for i in bits(todo) if not self.parents[i] & todo)

    def advance(self, todo, ready, batch):
        todo ^= batch
        ready ^= batch
        for i in bits(batch):
            for j in self.children[i]:
                if (1 << j) & todo and not self.parents[j] & todo:
                    ready |= 1 << j
        return todo, ready

    def consume(self, todo, sequence):
        ready = self.enabled(todo)
        used = []
        for d in sequence:
            batch = self.devices[d] & ready
            if batch:
                todo, ready = self.advance(todo, ready, batch)
                used.append(d)
        return todo, used

    def layers(self, todo):
        """Group writes by the number of same-device flushes forced downstream."""
        order = tuple(TopologicalSorter({i: bits(self.parents[i] & todo) for i in bits(todo)}).static_order())
        masks = {}
        for d, mask in self.devices.items():
            depths = {}
            groups = {}
            for i in reversed(order):
                depth = max((depths[j] for j in self.children[i] if j in depths), default=0)
                if mask & (1 << i):
                    depth += 1
                    groups[depth] = groups.get(depth, 0) | (1 << i)
                depths[i] = depth
            masks[d] = groups
        return masks

    def beam(self, todo, width, rng, deadline):
        """Merge equivalent states and rank them by excess cost and remaining work."""
        if not todo:
            return 0, ()
        prices = self.costs
        devices = list(self.devices.items())
        rng.shuffle(devices)
        groups = self.layers(todo)
        counts = {d: max(g, default=0) for d, g in groups.items()}
        bound = sum(prices[d] * n for d, n in counts.items())
        advance = rng.uniform(.2, .9)
        rate = rng.uniform(.3, 1.2) * bound / todo.bit_count()
        frontier = {todo: (0, self.enabled(todo), (), counts, bound)}
        best = float("inf"), ()
        while frontier:
            pool = {}
            for i, (remaining, (spent, ready, path, heights, lower)) in enumerate(frontier.items()):
                if i % 64 == 0 and time.monotonic() >= deadline:
                    raise TimeoutError
                for device, mask in devices:
                    batch = mask & ready
                    if not batch:
                        continue
                    cost = spent + prices[device]
                    if cost >= best[0]:
                        continue
                    state = remaining ^ batch
                    if not state:
                        best = cost, path + (device,)
                    elif state not in pool or cost < pool[state][0]:
                        # Only the flushed device can reduce its remaining chain count.
                        level = heights[device]
                        if state & groups[device][level]:
                            next_heights, next_lower = heights, lower
                        else:
                            next_heights = heights.copy()
                            next_heights[device] -= 1
                            next_lower = lower - prices[device]
                        if cost + next_lower >= best[0]:
                            continue
                        _, following = self.advance(remaining, ready, batch)
                        pool[state] = cost, following, path + (device,), next_heights, next_lower

            def score(item):
                left, (cost, _, _, _, lower) = item
                return cost + (1 + advance) * lower + rate * left.bit_count()

            frontier = dict(heapq.nsmallest(width, pool.items(), key=score))
        return best


def compact(forward, backward, sequence):
    """Remove flushes that do no work in a forward or backward replay."""
    while True:
        left, first = forward.consume(forward.all, sequence)
        right, second = backward.consume(backward.all, reversed(first))
        if left or right:
            raise ValueError("incomplete schedule")
        if len(second) == len(sequence):
            return first
        sequence = second[::-1]


def repair(forward, backward, sequence, a, b, width, rng, deadline):
    # A write belongs in the window only if neither fixed end can cover it.
    left, _ = forward.consume(forward.all, sequence[:a])
    right, _ = backward.consume(backward.all, reversed(sequence[b:]))
    middle = left & right
    if rng.randrange(2):
        _, path = backward.beam(middle, width, rng, deadline)
        path = path[::-1]
    else:
        _, path = forward.beam(middle, width, rng, deadline)
    return compact(forward, backward, sequence[:a] + list(path) + sequence[b:])


def solve(instance, seed, deadline, rounds=None):
    rng = random.Random(seed)
    forward = Problem(instance)
    backward = Problem(instance, reverse=True)
    initial = [k for kind, k in greedy.solve(instance) if kind == "flush"]
    best = compact(forward, backward, initial)

    def cost(path):
        return sum(forward.costs[d] for d in path)

    price = cost(best)
    groups = forward.layers(forward.all)
    bound = sum(forward.costs[d] * max(g, default=0) for d, g in groups.items())
    width, iteration = 16, 0
    try:
        while price > bound and (rounds is None or iteration < rounds) and time.monotonic() < deadline:
            graph = forward if iteration % 2 == 0 else backward
            _, path = graph.beam(graph.all, width, rng, deadline)
            candidate = compact(forward, backward, path if graph is forward else path[::-1])
            if cost(candidate) < price:
                best, price = candidate, cost(candidate)
            for _ in range(3):
                if price == bound or time.monotonic() >= deadline:
                    break
                length = min(len(best), rng.randint(8, 32))
                a = rng.randrange(len(best) - length + 1)
                candidate = repair(forward, backward, best, a, a + length, width, rng, deadline)
                if cost(candidate) <= price:
                    best, price = candidate, cost(candidate)
            iteration += 1
            if iteration % 2 == 0:
                width = min(width * 2, 2048)
    except TimeoutError:
        pass
    return operations(instance, best)


if __name__ == "__main__":
    start = time.monotonic()
    parser = argparse.ArgumentParser()
    parser.add_argument("instance")
    parser.add_argument("out")
    parser.add_argument("--seconds", type=float, default=18.)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    instance = json.loads(Path(args.instance).read_bytes())
    ops = solve(instance, args.seed, start + args.seconds)
    Path(args.out).write_text(json.dumps({"ops": ops}))
