"""Repack related categories by covering their items with feasible bins."""

import argparse
import json
import os
import random
import time
from collections import defaultdict


def emit(path, bins):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"bins": bins}, f)
    os.replace(tmp, path)


class Pack:
    def __init__(self, inst):
        self.w = {x["id"]: x["w"] for x in inst["items"]}
        self.v = {x["id"]: x["v"] for x in inst["items"]}
        self.c = {x["id"]: x["cat"] for x in inst["items"]}
        self.W, self.V = inst["weight_cap"], inst["volume_cap"]
        self.items = defaultdict(list)
        for i in self.c:
            self.items[self.c[i]].append(i)
        cats = set(self.items)
        self.adj = {c: cats - {c} for c in cats}
        for c, d in inst["conflicts"]:
            self.adj[c].discard(d)
            self.adj[d].discard(c)
        self.cache = {}

    def initial(self):
        bins = []
        loads = []
        for i in sorted(self.c, key=lambda j: -(self.w[j] + self.v[j])):
            a, b, c = self.w[i], self.v[i], self.c[i]
            best = None
            for j, (u, v, cs) in enumerate(loads):
                if u + a > self.W or v + b > self.V:
                    continue
                if c not in cs and (len(cs) == 2 or not cs <= self.adj[c]):
                    continue
                value = (max(self.W - u - a, self.V - v - b), -u - v, j)
                if best is None or value < best:
                    best = value
            if best is None:
                loads.append((a, b, {c}))
                bins.append([i])
            else:
                j = best[-1]
                u, v, cs = loads[j]
                loads[j] = (u + a, v + b, cs | {c})
                bins[j].append(i)
        return bins

    def blocks(self):
        # Links inside dense neighborhoods tend to have several common neighbors.
        graph = {c: {d for d in links if len(links & self.adj[d]) >= 2} for c, links in self.adj.items()}
        remaining = set(graph)
        groups = []
        while remaining:
            start = max(remaining, key=lambda c: len(graph[c] & remaining))
            chosen = {start}
            remaining.remove(start)
            while remaining and len(chosen) < 12:
                front = set().union(*(graph[c] for c in chosen)) & remaining
                if not front:
                    break
                q = max(front, key=lambda c: (len(graph[c] & chosen), len(graph[c] & remaining), -c))
                remaining.remove(q)
                chosen.add(q)
            groups.append(chosen)
        big = [s for s in groups if len(s) >= 4]
        for g in groups:
            if len(g) >= 4:
                continue
            neighbors = set().union(*(self.adj[c] for c in g))
            choices = [s for s in big if len(s) + len(g) <= 13 and s & neighbors]
            if choices:
                max(choices, key=lambda s: len(s & neighbors)).update(g)
            else:
                big.append(g)
        return big

    def patterns(self, ids):
        if ids in self.cache:
            return self.cache[ids]
        order = sorted(ids, key=lambda i: self.w[i] + self.v[i])
        result = []

        def extend(start, W, V, group):
            added = False
            for k in range(start, len(order)):
                i = order[k]
                if self.w[i] <= W and self.v[i] <= V:
                    added = True
                    extend(k + 1, W - self.w[i], V - self.v[i], group + (i,))
            if (
                not added
                and group
                and not any(self.w[i] <= W and self.v[i] <= V and i not in group for i in order)
            ):
                result.append(group)

        extend(0, self.W, self.V, ())
        self.cache[ids] = result
        return result

    def columns(self, scope):
        bycat = defaultdict(list)
        for g in scope:
            for i in g:
                bycat[self.c[i]].append(i)
        cats = set(bycat)
        for c in sorted(cats):
            neighbors = self.adj[c] & cats
            left = tuple(sorted(bycat[c]))
            if not neighbors:
                yield from self.patterns(left)
            for d in sorted(neighbors):
                if c < d:
                    yield from self.patterns(left + tuple(sorted(bycat[d])))

    def repack(self, scope, seed, seconds, deadline):
        from ortools.sat.python import cp_model as cp

        columns = list(dict.fromkeys(self.columns(scope)))
        if time.monotonic() >= deadline:
            return scope, False
        model = cp.CpModel()
        select = [model.new_bool_var("") for _ in columns]
        covers = defaultdict(list)
        for g, x in zip(columns, select):
            for i in g:
                covers[i].append(x)
        for options in covers.values():
            model.add_bool_or(options)
        cost = cp.LinearExpr.sum(select)
        model.add(cost < len(scope))
        model.minimize(cost)
        solver = cp.CpSolver()
        solver.parameters.num_workers = 1
        solver.parameters.linearization_level = 2
        solver.parameters.random_seed = seed
        solver.parameters.max_time_in_seconds = min(seconds, deadline - time.monotonic())
        if solver.parameters.max_time_in_seconds <= 0:
            return scope, False
        status = solver.solve(model)
        if status == cp.INFEASIBLE:
            return scope, True
        if status not in (cp.OPTIMAL, cp.FEASIBLE):
            return scope, False
        used = set()
        sol = []
        for g, x in zip(columns, select):
            if solver.boolean_value(x):
                part = [i for i in g if i not in used]
                if part:
                    sol.append(part)
                    used.update(part)
        assert used == {i for g in scope for i in g}
        return sol, status == cp.OPTIMAL

    def improve(self, bins, rng, deadline, notify):
        blocks = self.blocks()
        owners = {c: j for j, block in enumerate(blocks) for c in block}
        neighbors = []
        for j, block in enumerate(blocks):
            others = {owners[d] for c in block for d in self.adj[c]}
            neighbors.append(sorted(others - {j}))
        order = list(range(len(blocks)))
        cache = set()
        for radius in range(10000):
            rng.shuffle(order)
            for index in order:
                if time.monotonic() >= deadline:
                    return bins
                area = set(blocks[index])
                if radius >= 2 and neighbors[index]:
                    other = rng.choice(neighbors[index])
                    if radius % 3 == 0:
                        extra = sorted(set().union(*(self.adj[c] for c in area)) - area)
                        area.update(rng.sample(extra, rng.randint(1, min(4, len(extra)))))
                    else:
                        area.update(blocks[other])
                        if radius >= 5 and radius % 3 == 2:
                            options = sorted(set(neighbors[other] + neighbors[index]) - {index, other})
                            if options:
                                area.update(blocks[rng.choice(options)])
                scope = []
                rest = []
                for g in bins:
                    (scope if any(self.c[i] in area for i in g) else rest).append(g)
                key = frozenset(i for g in scope for i in g)
                if key in cache:
                    continue
                result, proven = self.repack(
                    scope, rng.randrange(2**30), min(5.0, 0.35 * 2 ** min(radius, 4)), deadline
                )
                if proven:
                    cache.add(key)
                if len(result) < len(scope):
                    bins = rest + result
                    notify(bins)
            if not any(neighbors) and len(cache) >= len(blocks):
                break
        return bins


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("inst")
    parser.add_argument("out")
    parser.add_argument("--seconds", type=float, default=18.0)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    start = time.monotonic()
    with open(args.inst) as f:
        problem = Pack(json.load(f))

    def notify(bins):
        emit(args.out, bins)
        if args.verbose:
            print(len(bins), round(time.monotonic() - start, 3), flush=True)

    initial = problem.initial()
    notify(initial)
    problem.improve(initial, random.Random(args.seed), start + args.seconds * 0.97 - 0.3, notify)


if __name__ == "__main__":
    main()
