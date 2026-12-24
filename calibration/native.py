"""Audit archived certificates using only standard-library arithmetic."""

import ast
import json
import operator
from fractions import Fraction as F
from statistics import mean

from .fresh import HERE
from .mlagent import BASE, LOW, PCTS


def expression(text):
    numbers = []

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) == int:
            numbers.append(node.value)
            return F(node.value)
        if not isinstance(node, ast.BinOp):
            raise TypeError("unexpected token")
        op = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
        }[type(node.op)]
        return op(visit(node.left), visit(node.right))

    value = visit(ast.parse(text, mode="eval").body)
    return sorted(numbers), value


def report():
    puzzles = json.loads((HERE / "puzzles.json").read_text())
    assert len({p for p, x in puzzles}) == len(puzzles) == 1362
    for p, x in puzzles:
        assert expression(x) == (sorted(map(int, p.split())), 24)
    episodes = json.loads((HERE / "episodes.json").read_text())
    gym = {}
    for name, result in episodes.items():
        if result["target"] is None:
            assert name == "Pendulum-v1" and not result["returns"]
            continue
        means = {k: round(mean(v), 7) for k, v in result["returns"].items()}
        assert all(len(v) == 100 for v in result["returns"].values())
        gym[name] = {
            "means": means,
            "target": result["target"],
            "best": max(means.values()),
        }
    check = json.loads((HERE / "comparator.json").read_text())
    assert set(check["probes"]) == set(BASE)
    ties = 0
    for name, v in BASE.items():
        for p in PCTS:
            tie, accepted, larger = check["probes"][name][str(p)]
            assert (
                F(tie) == F(v) * (1 + (-1 if name in LOW else 1) * F(p, 100)) and larger
            )
            raw = (float(F(tie)) - float(v)) / float(v)
            assert accepted == ((-raw if name in LOW else raw) > p / 100)
            ties += accepted
    for p in PCTS:
        changed = [
            i
            for i in range(1, 25001)
            if (
                ((i / 25000 - 0.5) / 0.5 > p / 100)
                != (100 * (2 * i - 25000) > p * 25000)
            )
        ]
        assert changed == check["imdb_differences"][str(p)]
    return {
        "game24": len(puzzles),
        "gym": gym,
        "grid": check["imdb_differences"],
        "tie_passes": ties,
    }


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
