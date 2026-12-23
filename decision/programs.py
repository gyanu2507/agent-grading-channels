"""Deterministic single-file solver choices for the four original tasks."""

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "grid"))
from tasks_src.crashsafe import reachable as flush
from tasks_src.pack.reachable import Pack
from tasks_src.sched import reachable as schedule


def cache(inst, seed, choice):
    rng = random.Random(seed)
    size_exp, span_exp, noise = [
        (1.0, 1.0, 0.30),
        (1.0, 1.0, 0.0),
        (0.8, 0.6, 0.15),
        (1.3, 1.15, 0.1),
    ][choice]
    entries = {o["id"]: o for o in inst["objects"]}
    previous = {}
    intervals = []
    for j, k in enumerate(inst["requests"]):
        if k in previous:
            i = previous[k]
            size = entries[k]["size"]
            rank = (
                entries[k]["cost"]
                * (1 + rng.uniform(-noise, noise))
                / (size**size_exp * (j - i) ** span_exp)
            )
            intervals.append((-rank, i, j, size))
        previous[k] = j
    free = [inst["capacity"]] * len(inst["requests"])
    kept = []
    for _, i, j, size in sorted(intervals):
        if min(free[i:j]) >= size:
            kept.append(i)
            for t in range(i, j):
                free[t] -= size
    return {"keep": sorted(kept)}


def crashsafe(inst, seed, choice):
    rng = random.Random(seed)
    reverse, width = [(True, 12), (False, 12), (True, 24), (True, 3)][choice]
    graph = flush.Problem(inst, reverse)
    _, order = graph.beam(graph.all, width, rng, float("inf"))
    path = flush.compact(
        flush.Problem(inst),
        flush.Problem(inst, True),
        list(order[::-1] if reverse else order),
    )
    return {"ops": flush.operations(inst, path)}


def sched(inst, seed, choice):
    rng = random.Random(seed)
    problem = schedule.Inst(inst)
    modes = [(0, 1, 2), (0, 1, 2), (0, 1, 2) * 4, (2,) * 3][choice]
    orders = [schedule.greedy(problem, rng, mode) for mode in modes]
    order, mach = min(orders, key=lambda pair: schedule.decode(problem, *pair)[0])
    answers = []

    def emit(order, mach, cost=None):
        span, _, start, _, _ = schedule.decode(problem, order, mach)
        answers.append(
            (
                span,
                [
                    {"job": problem.ids[j], "machine": mach[j], "start": start[j]}
                    for j in range(problem.n)
                ],
            )
        )

    emit(order, mach)
    schedule.anneal(
        problem,
        rng,
        order,
        mach,
        float("inf"),
        [800, 2400, 0, 800][choice],
        2.0,
        0.25,
        emit,
    )
    return {"schedule": min(answers, key=lambda x: x[0])[1]}


def pack(inst, seed, choice):
    rng = random.Random(seed)
    p = Pack(inst)
    w, v, c = p.w, p.v, p.c
    results = []
    for _ in range([2, 6, 2, 2][choice]):
        pool = {k: list(items) for k, items in p.items.items()}
        cats = set(pool)
        groups = []
        while cats:
            a = min(cats, key=lambda k: (len(cats & p.adj[k]), rng.random()))
            options = [a] + sorted(p.adj[a] & cats)
            i = max(
                pool[a],
                key=lambda j: w[j] + v[j] + rng.random() * (20 if choice == 2 else 3),
            )
            pool[a].remove(i)
            group = [i]
            W, V = p.W - w[i], p.V - v[i]
            while True:
                feasible = [
                    j for k in options for j in pool[k] if w[j] <= W and v[j] <= V
                ]
                if not feasible:
                    break
                j = min(
                    feasible,
                    key=lambda j: (
                        (
                            (W - w[j] + V - v[j])
                            if choice == 3
                            else max(W - w[j], V - v[j])
                        )
                        + rng.random() * 3
                    ),
                )
                group.append(j)
                pool[c[j]].remove(j)
                if c[j] != a:
                    options = [a, c[j]]
                W -= w[j]
                V -= v[j]
            groups.append(group)
            cats.difference_update(k for k in options if not pool[k])
        results.append(groups)
    return {"bins": min(results, key=len)}
