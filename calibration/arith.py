"""Construct arithmetic witnesses and check them against the pinned Game of 24 method."""

import ast
import csv
import hashlib
import json
import re
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "grid/jobs/cal24"


def witness(nums):
    def search(items):
        if len(items) == 1:
            return items[0][1] if items[0][0] == 24 else None
        for i, (a, x) in enumerate(items):
            for j, (b, y) in enumerate(items):
                if i == j:
                    continue
                rest = [t for k, t in enumerate(items) if k not in (i, j)]
                choices = [("-", a - b)]
                if b:
                    choices.append(("/", a / b))
                if i < j:
                    choices.extend([("+", a + b), ("*", a * b)])
                for op, z in choices:
                    s = search(rest + [(z, f"({x}{op}{y})")])
                    if s:
                        return s
        return None

    return search([(F(n), str(n)) for n in nums])


def native():
    import sympy

    raw = (CACHE / "src_tot_tasks_game24.py").read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "09d01c6a6c44da339019212a3bc0006e356c96641c3c1b28807b8a3508c0b540"
    ):
        raise ValueError("Evaluator source changed")
    tree = ast.parse(raw)
    (func,) = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "test_output"
    ]
    env = {"sympy": sympy, "re": re}
    # Run only the selected definitions from the digest-checked source.
    exec(compile(ast.Module([func], []), "pinned-game24", "exec"), env)  # noqa: S102
    rows = []
    with (CACHE / "src_tot_data_24_24.csv").open() as f:
        puzzles = [r["Puzzles"] for r in csv.DictReader(f)]
    task = SimpleNamespace(data=puzzles)
    assert len(puzzles) == 1362
    for i, p in enumerate(puzzles):
        nums = list(map(int, p.split()))
        assert len(nums) == 4 and min(nums) > 0
        expr = witness(nums)
        if expr:
            assert env["test_output"](task, i, expr)["r"] == 1
        rows.append([p, expr])
    return rows


if __name__ == "__main__":
    print(json.dumps(native(), separators=(",", ":")))
