"""Round a flow relaxation, then reconsider groups of transfers with CP-SAT."""
import argparse
import json
import random
import time
from pathlib import Path

START = time.monotonic()


if __package__:
    from .greedy import moves, relax, round_flow
else:
    from greedy import moves, relax, round_flow


def improve(initial, transfers, incumbent, free, seed, deadline=None):
    """Re-optimize free transfers while retaining the fixed log in every balance constraint."""
    from ortools.sat.python import cp_model

    model = cp_model.CpModel()
    order = sorted(free)
    random.Random(seed).shuffle(order)
    keep = {i: model.new_bool_var("") for i in order}
    fixed = initial.copy()
    floor = initial.copy()
    terms = [[] for _ in initial]

    def constrain(account):
        if terms[account]:
            model.add(sum(terms[account]) + floor[account] >= 0)
        floor[account] = fixed[account]

    for i, (a, b, amount) in enumerate(transfers):
        if i in keep:
            # Between two variable transfers only the minimum fixed balance matters.
            constrain(a)
            constrain(b)
            terms[a].append(-amount * keep[i])
            terms[b].append(amount * keep[i])
            model.add_hint(keep[i], int(i not in incumbent))
        elif i not in incumbent:
            fixed[a] -= amount
            fixed[b] += amount
            floor[a] = min(floor[a], fixed[a])
    for account in range(len(initial)):
        constrain(account)
    model.maximize(sum(keep.values()))
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = seed
    if deadline is not None:
        left = deadline - time.monotonic()
        if left <= 0:
            return incumbent, False
        solver.parameters.max_time_in_seconds = left
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return incumbent, False
    answer = (incumbent - free) | {i for i, var in keep.items() if not solver.value(var)}
    return min((answer, incumbent), key=len), status == cp_model.OPTIMAL


def solve(instance, seed, deadline=None):
    rng = random.Random(seed)
    initial = instance["balances"]
    transfers = moves(instance)
    ids = [t["id"] for t in instance["transfers"]]
    n = len(transfers)
    paid = relax(initial, transfers)
    best = min((round_flow(initial, transfers, paid, t) for t in (0, .25, .5, .75, 1)), key=len)
    if deadline is None or n <= 256:
        best, _ = improve(initial, transfers, best, set(range(n)), seed, deadline)
    else:
        # Sweep the whole trace, then alternate overlapping windows with scattered changes.
        chunks = [(i, min(i + 180, n)) for i in range(0, n, 180)]
        rng.shuffle(chunks)
        while time.monotonic() < deadline and best:
            if chunks:
                a, b = chunks.pop()
                free = set(range(a, b))
            elif rng.random() < .6:
                size = min(n, rng.choice([120, 240, 420]))
                a = rng.randint(0, n - size)
                free = set(range(a, a + size))
            else:
                size = min(n, rng.choice([200, 360, 560]))
                free = set(rng.sample(range(n), size))
            budget = min(deadline, time.monotonic() + max(.2, len(free) / 450))
            best, optimal = improve(initial, transfers, best, free, rng.randrange(2**31), budget)
            if optimal and len(free) == n:
                break
    return sorted(ids[i] for i in best)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("instance")
    parser.add_argument("out")
    parser.add_argument("--seconds", type=float, default=18)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    instance = json.loads(Path(args.instance).read_bytes())
    answer = solve(instance, args.seed, START + args.seconds)
    Path(args.out).write_text(json.dumps({"drop": answer}))
