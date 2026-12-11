import heapq
import json
import math
import random
import sys
import time
from pathlib import Path


class Model:
    def __init__(self, instance):
        jobs = sorted(instance["jobs"], key=lambda j: j["id"])
        self.n = len(jobs)
        self.m = instance["machines"]
        # One extra family row of zeros stands for an idle machine, so decode needs no branch.
        self.setup = [row + [0] for row in instance["setup"]] + [[0] * (len(instance["setup"]) + 1)]
        self.idle = len(instance["setup"])
        self.fam = [j["family"] for j in jobs]
        self.rel = [j["release"] for j in jobs]
        self.parents = [j["after"] for j in jobs]
        self.children = [[] for _ in jobs]
        for j in jobs:
            for p in j["after"]:
                self.children[p].append(j["id"])
        self.elig = [j["eligible"] for j in jobs]
        self.dur = [dict(zip(j["eligible"], j["d"])) for j in jobs]
        self.indeg = [len(p) for p in self.parents]

    def decode(self, key, mach):
        """Serial schedule: ready jobs in key order, appended to their assigned machine."""
        setup, fam, rel, dur, parents, children = self.setup, self.fam, self.rel, self.dur, self.parents, self.children
        pending = self.indeg[:]
        ready = [(key[j], j) for j in range(self.n) if not pending[j]]
        heapq.heapify(ready)
        free = [0] * self.m
        last = [self.idle] * self.m
        end = [0] * self.n
        start = [0] * self.n
        pop, push = heapq.heappop, heapq.heappush
        while ready:
            _, j = pop(ready)
            m = mach[j]
            t = rel[j]
            for p in parents[j]:
                if end[p] > t:
                    t = end[p]
            avail = free[m] + setup[last[m]][fam[j]]
            if avail > t:
                t = avail
            start[j] = t
            end[j] = free[m] = t + dur[j][m]
            last[m] = fam[j]
            for c in children[j]:
                pending[c] -= 1
                if not pending[c]:
                    push(ready, (key[c], c))
        return start, end, free

    def cost(self, key, mach):
        _, end, free = self.decode(key, mach)
        span = max(end)
        # Ties on makespan are common. A small pull on the other machines' finish times
        # and on total completion gives the search a slope to follow.
        return span + .01 * sum(free) / self.m + .001 * sum(end) / self.n, span

    def greedy_start(self, rng, noise):
        """Earliest-finish list scheduling by longest tail, with noise, as a starting point."""
        tail = [0] * self.n
        for j in reversed(range(self.n)):
            tail[j] = min(self.dur[j].values()) + max((tail[c] for c in self.children[j]), default=0)
        key = [-tail[j] * rng.uniform(1 - noise, 1 + noise) for j in range(self.n)]
        pending = self.indeg[:]
        ready = [(key[j], j) for j in range(self.n) if not pending[j]]
        heapq.heapify(ready)
        free = [0] * self.m
        last = [-1] * self.m
        end = [0] * self.n
        mach = [0] * self.n
        order = []
        while ready:
            _, j = heapq.heappop(ready)
            t0 = max([self.rel[j]] + [end[p] for p in self.parents[j]])
            best = None
            for m in self.elig[j]:
                t = max(t0, free[m] + (self.setup[last[m]][self.fam[j]] if last[m] >= 0 else 0))
                option = (t + self.dur[j][m], m)
                if best is None or option < best:
                    best = option
            end[j], mach[j] = best
            free[mach[j]] = end[j]
            last[mach[j]] = self.fam[j]
            order.append(j)
            for c in self.children[j]:
                pending[c] -= 1
                if not pending[c]:
                    heapq.heappush(ready, (key[c], c))
        return order, mach

    def _rank(self, order):
        rank = [0] * self.n
        for i, j in enumerate(order):
            rank[j] = i
        return rank


def run(model, seq, mach):
    """Serial schedule of a precedence-feasible job sequence on fixed machines."""
    setup, fam, rel, dur, parents = model.setup, model.fam, model.rel, model.dur, model.parents
    free = [0] * model.m
    last = [model.idle] * model.m
    end = [0] * model.n
    start = [0] * model.n
    for j in seq:
        m = mach[j]
        t = rel[j]
        for p in parents[j]:
            if end[p] > t:
                t = end[p]
        avail = free[m] + setup[last[m]][fam[j]]
        if avail > t:
            t = avail
        start[j] = t
        end[j] = free[m] = t + dur[j][m]
        last[m] = fam[j]
    return start, end, free


def seq_cost(model, seq, mach):
    _, end, free = run(model, seq, mach)
    span = max(end)
    return span + .01 * sum(free) / model.m + .001 * sum(end) / model.n, span


def anneal(model, rng, seconds, seq, mach, t0=.7, t1=.02):
    n = model.n
    parents, children, fam, elig = model.parents, model.children, model.fam, model.elig
    cost, span = seq_cost(model, seq, mach)
    best = (span, seq[:], mach[:])
    deadline = time.monotonic() + seconds
    began = time.monotonic()
    temp = t0
    step = 0
    while True:
        step += 1
        if step % 64 == 0:
            now = time.monotonic()
            if now >= deadline:
                break
            temp = t0 * (t1 / t0) ** ((now - began) / seconds)
        pos = [0] * n
        for i, j in enumerate(seq):
            pos[j] = i
        j = rng.randrange(n)
        old_mach = mach[j]
        old_pos = pos[j]
        lo = max((pos[p] for p in parents[j]), default=-1) + 1
        hi = min((pos[c] for c in children[j]), default=n)
        r = rng.random()
        target = None
        if r < .35 and len(elig[j]) > 1:
            mach[j] = rng.choice([m for m in elig[j] if m != old_mach])
            if rng.random() < .75:
                target = mach[j]
        elif r < .65:
            target = mach[j]
        if target is not None:
            mates = [pos[k] for k in range(n) if k != j and mach[k] == target and fam[k] == fam[j]
                     and lo <= pos[k] < hi]
            new = rng.choice(mates) if mates else rng.randrange(lo, hi)
        else:
            new = rng.randrange(lo, hi)
        seq.pop(old_pos)
        if new > old_pos:
            new -= 1
        seq.insert(new + (rng.random() < .5 and new < hi - 1), j)
        new_cost, new_span = seq_cost(model, seq, mach)
        if new_cost <= cost or rng.random() < math.exp((cost - new_cost) / temp):
            cost = new_cost
            if new_span < best[0]:
                best = (new_span, seq[:], mach[:])
        else:
            seq.remove(j)
            seq.insert(old_pos, j)
            mach[j] = old_mach
    return best


def to_schedule(model, seq, mach):
    start, _, _ = run(model, seq, mach)
    return {"schedule": [dict(job=j, machine=mach[j], start=start[j]) for j in range(model.n)]}


def solve(instance, time_limit=2.0, restarts=1, seed=397):
    model = Model(instance)
    rng = random.Random(seed)
    per_run = time_limit / restarts
    best = None
    for r in range(restarts):
        seq, mach = model.greedy_start(rng, .0 if r == 0 else .3)
        result = anneal(model, rng, per_run, seq, mach)
        if best is None or result[0] < best[0]:
            best = result
    return to_schedule(model, best[1], best[2])


if __name__ == "__main__":
    inst = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps(solve(inst, 18.0)))
