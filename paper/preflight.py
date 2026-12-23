"""Check a panel of positive integer costs before exposing it to agents."""

import json
import sys
from fractions import Fraction


def check(greedy, reference, lower=None, candidate=None):
    """Assume feasible greedy, reference and candidate costs and a proved lower bound."""
    costs = [greedy, reference]
    if candidate is not None:
        costs.append(candidate)
    if any(type(x) is not int or x < 1 for x in costs):
        raise ValueError("Expected positive integer costs")
    best = min(costs)
    if lower is None:
        lower = 1
    if type(lower) is not int or not 1 <= lower <= best:
        raise ValueError("Invalid or inconsistent lower bound")
    base = min(Fraction(1), Fraction(reference, greedy))
    target = base + Fraction(1, 20)

    def status(bound):
        limit = reference // bound
        if best <= limit:
            return "feasible"
        if lower > limit:
            return "blocked"
        return "unresolved"

    return {
        "max_cost": reference // target,
        "reference_passes": target <= 1,
        "original": status(target),
        "capped": status(min(target, Fraction(1))),
        "one_point": status(base + Fraction(1, 100)),
        "greedy_passes_cap": Fraction(reference, greedy) >= min(target, Fraction(1)),
    }


def panel(inputs):
    if not isinstance(inputs, list) or len(inputs) != 5:
        raise ValueError("Provide five inputs, each with greedy and reference costs")
    results = [check(**item) for item in inputs]

    def summarize(rule, required=5):
        feasible = sum(r[rule] == "feasible" for r in results)
        blocked = sum(r[rule] == "blocked" for r in results)
        if feasible >= required:
            return "feasible"
        if 5 - blocked < required:
            return "blocked"
        return "unresolved"

    return {
        "inputs": results,
        "original": summarize("original"),
        "capped": summarize("capped"),
        "one_point": summarize("one_point"),
        "four_of_five": summarize("original", 4),
    }


if __name__ == "__main__":
    try:
        print(json.dumps(panel(json.load(sys.stdin)), indent=2))
    except (TypeError, ValueError) as error:
        raise SystemExit(str(error)) from error
