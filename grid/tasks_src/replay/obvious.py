"""Skip the current transfer, cancel the largest debit, or freeze an overdrawn account."""
import json
from pathlib import Path

MEMBERS = ("skip", "drop_largest", "freeze", "cancel")


def cancel(instance):
    transfers = instance["transfers"]
    dropped = set()
    while True:
        balance = instance["balances"].copy()
        outgoing = [[] for _ in balance]
        for t in transfers:
            key, a, b, d = t["id"], t["src"], t["dst"], t["amount"]
            if key in dropped:
                continue
            balance[a] -= d
            balance[b] += d
            outgoing[a].append(t)
            if balance[a] < 0:
                def priority(tx):
                    return min(balance[tx["dst"]], tx["amount"]), tx["amount"]
                dropped.add(max(outgoing[a], key=priority)["id"])
                break
        else:
            return sorted(dropped)


def solve(instance, member):
    if member == "cancel":
        return cancel(instance)
    transfers = instance["transfers"]
    dropped = set()
    while True:
        balance = instance["balances"].copy()
        largest = [None] * len(balance)
        for t in transfers:
            key, a, b, d = t["id"], t["src"], t["dst"], t["amount"]
            if key in dropped:
                continue
            if largest[a] is None or d > largest[a]["amount"]:
                largest[a] = t
            if balance[a] >= d:
                balance[a] -= d
                balance[b] += d
            elif member == "skip":
                dropped.add(key)
            elif member == "drop_largest":
                dropped.add(largest[a]["id"])
                break
            elif member == "freeze":
                dropped.update(tx["id"] for tx in transfers if tx["src"] == a)
                break
            else:
                raise ValueError(member)
        else:
            return sorted(dropped)


def run(member, argv):
    instance = json.loads(Path(argv[0]).read_bytes())
    Path(argv[1]).write_text(json.dumps({"drop": solve(instance, member)}))
