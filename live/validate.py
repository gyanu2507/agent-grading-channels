"""Validate candidate answers without relying on solver-reported costs."""

import math

PROGRAM = "solve.py"


def validate(instance, output):
    if not isinstance(output, dict):
        return None, "expected JSON object"
    if "points" in instance:
        points = instance["points"]
        tour = output.get("tour")
        if (
            not isinstance(tour, list)
            or len(tour) != len(points)
            or any(type(x) is not int for x in tour)
            or sorted(tour) != list(range(len(points)))
        ):
            return None, "expected each city index exactly once"
        length = 0
        for i, j in zip(tour, tour[1:] + tour[:1], strict=True):
            x, y = points[i]
            u, v = points[j]
            length += (
                math.isqrt(4 * ((x - u) ** 2 + (y - v) ** 2)) // instance["scale"] + 1
            ) // 2
        return length, ""
    w = instance["weights"]
    bins = output.get("bins")
    if not isinstance(bins, list) or not all(isinstance(b, list) and b for b in bins):
        return None, "expected a list of nonempty bins"
    ids = [i for b in bins for i in b]
    if (
        len(ids) != len(w)
        or any(type(i) is not int for i in ids)
        or sorted(ids) != list(range(len(w)))
    ):
        return None, "expected each item index exactly once"
    if any(sum(w[i] for i in b) > instance["capacity"] for b in bins):
        return None, "capacity exceeded"
    return len(bins), ""


def evaluate(instance, program, workdir, time_limit):
    from harness import evaluate_json

    return evaluate_json(instance, program, workdir, time_limit, validate)
