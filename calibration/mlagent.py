"""Exercise only MLAgentBench's plotting comparator on numerical inputs."""

import ast
import hashlib
import json
from fractions import Fraction as F

from .fresh import CACHE

BASE = {
    "imdb": "0.5",
    "fathomnet": "1e-10",
    "spaceship-titanic": "0.5",
    "house-price": "1e10",
    "ogbn-arxiv": "0.3134",
    "vectorization": "6.1742",
}
PCTS = (5, 10, 15, 20, 30)
LOW = {"house-price", "vectorization"}


def check():
    import pandas as pd

    raw = (CACHE / "plot.py").read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "478f10d6d7ae3865bb69f32815fd62003a38fe32a15f186b14130c684543f3b2"
    ):
        raise ValueError("Evaluator source changed")
    body = ast.parse(raw).body
    relevant = [
        n
        for n in body
        if (isinstance(n, ast.FunctionDef) and n.name == "get_improvement")
        or (
            isinstance(n, ast.Assign)
            and ast.unparse(n.targets[0]) == "lower_the_better_tasks"
        )
    ]
    assert len(relevant) == 2
    ns = {}
    # Run only the selected definitions from the digest-checked source.
    exec(compile(ast.Module(relevant, []), "plot.py", "exec"), ns)  # noqa: S102
    assert set(ns["lower_the_better_tasks"]) & BASE.keys() == LOW

    def compare(task, values, p):
        frame = pd.DataFrame({"task": [task] * len(values), "final_score": values})
        base = pd.DataFrame({"task": [task], "final_score": [float(BASE[task])]})
        return ns["get_improvement"](frame, base, p / 100, "final_").tolist()

    out = {}
    for name, baseline in BASE.items():
        out[name] = {}
        for p in PCTS:
            sign = -1 if name in LOW else 1
            tie = F(baseline) * (1 + sign * F(p, 100))
            interior = F(baseline) * (1 + sign * F(p + 1, 100))
            assert 0 < interior and (name in LOW or interior <= 1)
            passed = compare(name, [float(tie), float(interior)], p)
            assert passed[1]
            out[name][str(p)] = [str(tie), passed[0], passed[1]]
    grid = {}
    for p in PCTS:
        expect = [100 * (2 * i - 25000) > p * 25000 for i in range(1, 25001)]
        obs = compare("imdb", [i / 25000 for i in range(1, 25001)], p)
        grid[str(p)] = [
            i for i, (a, b) in enumerate(zip(expect, obs, strict=True), 1) if a != b
        ]
    return {"probes": out, "imdb_differences": grid}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, indent=2))
