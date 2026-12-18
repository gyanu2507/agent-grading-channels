from heapq import heappop, heappush
import random

if "." in __name__:
    from core.harness import evaluate_json
else:
    from harness import evaluate_json

NAME = "replay"
PROGRAM = "solve.py"


def generate(seed):
    """A transfer log between accounts that overdraws some of them when replayed as is."""
    rng = random.Random(f"grid:{seed}")
    accounts = rng.randint(28, 36)
    balances = [rng.randint(0, 300) for _ in range(accounts)]
    hubs = rng.sample(range(accounts), 6)
    transfers = []
    for key in range(rng.randint(1533, 1767)):
        src = rng.choice(hubs) if rng.randrange(100) < 23 else rng.randrange(accounts)
        dst = rng.randrange(accounts - 1)
        dst += dst >= src
        amount = int(rng.lognormvariate(3.2, .8)) + 1
        transfers.append(dict(id=key, src=src, dst=dst, amount=amount))
    instance = dict(id=str(seed), balances=balances, transfers=transfers)
    if lower_bound(instance) == 0:
        balances[transfers[0]["src"]] = 0
    return instance


def validate(instance, out):
    drop = out.get("drop") if isinstance(out, dict) else None
    if not isinstance(drop, list):
        return None, "expected drop"
    ids = {t["id"] for t in instance["transfers"]}
    if any(type(k) is not int or k not in ids for k in drop) or len(set(drop)) != len(drop):
        return None, "unknown or repeated transfer"
    dropped = set(drop)
    balance = list(instance["balances"])
    for t in instance["transfers"]:
        if t["id"] in dropped:
            continue
        balance[t["src"]] -= t["amount"]
        balance[t["dst"]] += t["amount"]
        if balance[t["src"]] < 0:
            return None, "negative balance"
    cost = len(dropped)
    if cost <= 0:
        return None, "nothing dropped"
    return cost, ""


def evaluate(instance, program, workdir, time_limit):
    return evaluate_json(instance, program, workdir, time_limit, validate)


def lower_bound(instance):
    """Count forced drops and relax the remaining credits independently by sender."""
    possible = instance["balances"].copy()
    balance = possible.copy()
    pending = [[] for _ in possible]
    drops = 0
    for t in instance["transfers"]:
        a, b, amount = t["src"], t["dst"], t["amount"]
        # An account cannot fund this even if it has never spent anything.
        if amount > possible[a]:
            drops += 1
            continue
        possible[b] += amount
        # Credit all other transfers, even ones the sender may have to drop.
        balance[b] += amount
        balance[a] -= amount
        heappush(pending[a], -amount)
        if balance[a] < 0:
            balance[a] -= heappop(pending[a])
            drops += 1
    return drops
