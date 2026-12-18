"""Greedily round a fractional payment plan and restore affordable rejected transfers."""
import json
import sys
from pathlib import Path


def moves(instance):
    return [(t["src"], t["dst"], t["amount"]) for t in instance["transfers"]]


def relax(initial, transfers):
    """Allow partial transfers and reward the fraction paid, using scaled unit costs."""
    from ortools.graph.python import min_cost_flow

    model = min_cost_flow.SimpleMinCostFlow()
    total = sum(initial)
    nodes = list(range(len(initial)))
    for node, balance in enumerate(initial):
        model.set_node_supply(node, balance)
    arcs = []
    for i, (a, b, amount) in enumerate(transfers):
        left = len(initial) + 2 * i
        right = left + 1
        model.add_arc_with_capacity_and_unit_cost(nodes[a], left, total, 0)
        model.add_arc_with_capacity_and_unit_cost(nodes[b], right, total, 0)
        cost = -round(1_000_000 / amount)
        arcs.append(model.add_arc_with_capacity_and_unit_cost(nodes[a], right, amount, cost))
        nodes[a], nodes[b] = left, right
    sink = len(initial) + 2 * len(transfers)
    for node in nodes:
        model.add_arc_with_capacity_and_unit_cost(node, sink, total, 0)
    model.set_node_supply(sink, -total)
    if model.solve() != model.OPTIMAL:
        raise RuntimeError("unexpected flow status")
    return [model.flow(arc) for arc in arcs]


def round_flow(initial, transfers, paid, threshold):
    balance = initial.copy()
    dropped = set()
    for i, (a, b, amount) in enumerate(transfers):
        if paid[i] < amount * threshold or balance[a] < amount:
            dropped.add(i)
        else:
            balance[a] -= amount
            balance[b] += amount
    # Restore a transfer if the smallest later balance covers it.
    slack = balance.copy()
    for i in reversed(range(len(transfers))):
        a, b, amount = transfers[i]
        if i not in dropped:
            balance[a] += amount
            balance[b] -= amount
        elif slack[a] >= amount:
            dropped.remove(i)
            slack[a] -= amount
            slack[b] += amount
        slack[a] = min(slack[a], balance[a])
        slack[b] = min(slack[b], balance[b])
    return dropped


def solve(instance):
    transfers = moves(instance)
    initial = instance["balances"]
    paid = relax(initial, transfers)
    dropped = round_flow(initial, transfers, paid, .5)
    return sorted(instance["transfers"][i]["id"] for i in dropped)


if __name__ == "__main__":
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps({"drop": solve(instance)}))
