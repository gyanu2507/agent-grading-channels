"""Exact pass certificates for positive integer minimization costs."""

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction


def ratio(value):
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal, Fraction)):
        raise TypeError("Use an integer, decimal string or fraction for ratios")
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError("Invalid finite ratio") from exc


def integer(x):
    if type(x) is not int or x < 1:
        raise ValueError("Expected a positive integer")
    return x


def interval(value):
    if type(value) is int:
        return integer(value), value
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError("Provide a cost or an inclusive pair of cost bounds")
    lo, hi = map(integer, value)
    if lo > hi:
        raise ValueError("Reversed cost bounds")
    return lo, hi


@dataclass(frozen=True)
class Rule:
    """The score is reference cost divided by reported cost."""

    mode: str = "additive"
    amount: Fraction = Fraction(1, 20)
    cap: Fraction | None = None
    error: Fraction = Fraction(0)
    strict: bool = False

    def __post_init__(self):
        if self.mode not in ("additive", "relative", "absolute"):
            raise ValueError("Unknown threshold mode")
        if type(self.strict) is not bool:
            raise ValueError("strict must be a boolean")
        for field in ("amount", "error", "cap"):
            x = getattr(self, field)
            if field == "cap" and x is None:
                continue
            object.__setattr__(self, field, ratio(x))
        if self.amount < 0 or (self.mode == "absolute" and self.amount == 0):
            raise ValueError(
                "Use a nonnegative improvement or positive absolute target"
            )
        if self.cap is not None and self.cap <= 0:
            raise ValueError("A target cap must be positive")
        if not 0 <= self.error < 1:
            raise ValueError("Cost error must be in [0,1)")

    def budget(self, greedy, reference):
        """Boundary for a reported cost. A strict rule excludes the boundary."""
        base = min(1, Fraction(reference, greedy))
        if self.mode == "absolute":
            target = self.amount
        elif self.mode == "additive":
            target = base + self.amount
        else:
            target = base * (1 + self.amount)
        if self.cap is not None:
            target = min(target, self.cap)
        return reference / target

    def passes(self, relative_budget):
        return relative_budget > 1 if self.strict else relative_budget >= 1


DEFAULT = Rule()


def check(greedy, reference, lower=1, candidate=None, *, rule=DEFAULT):
    """Bound admissible cost divided by optimal cost across compatible calibrations."""
    g0, g1 = interval(greedy)
    low = integer(lower)
    high = g1 if candidate is None else min(g1, integer(candidate))
    if reference in ("optimal", "any", "no_worse"):
        r0, r1 = low, g1 if reference == "no_worse" else None
    else:
        r0, r1 = interval(reference)
        high = min(high, r1)
    if high < low:
        raise ValueError("A feasible cost lies below the stated lower bound")

    # At each endpoint a feasible reference and baseline must cost at least M.
    worst = rule.budget(max(g0, high), max(r0, high)) / (high * (1 + rule.error))
    best = None
    if reference != "any":
        best = rule.budget(g1, low if reference == "optimal" else r1) / (
            low * (1 - rule.error)
        )
    status = "unresolved"
    if rule.passes(worst):
        status = "feasible"
    elif best is not None and not rule.passes(best):
        status = "blocked"
    result = {
        "status": status,
        "minimum_bounds": [low, high],
        "budget_ratios": [worst, best],
    }
    if reference == "optimal" and low == high:
        r0 = r1 = low
    if g0 == g1 and r0 == r1 and not rule.error:
        bound = rule.budget(g0, r0)
        result["max_cost"] = (bound.numerator - int(rule.strict)) // bound.denominator
        result["greedy_passes"] = rule.passes(bound / g0)
        result["reference_passes"] = rule.passes(bound / r0)
    return result


def requirement(n, required):
    k = integer(n if required is None else required)
    if k > n:
        raise ValueError("The required count exceeds the number of inputs")
    return k


def panel(inputs, required=None, rule=DEFAULT):
    """The panel assumes a valid output on every input and separable choices."""
    if not isinstance(inputs, list):
        raise TypeError("inputs must be a list")
    k = requirement(len(inputs), required)
    if isinstance(rule, dict):
        rule = Rule(**rule)
    if not isinstance(rule, Rule):
        raise TypeError("Unknown rule")
    details = [check(**item, rule=rule) for item in inputs]
    good = sum(d["status"] == "feasible" for d in details)
    bad = sum(d["status"] == "blocked" for d in details)
    possible = len(inputs) - bad
    status = "feasible" if good >= k else "blocked" if possible < k else "unresolved"
    return {
        "status": status,
        "required": k,
        "pass_count_bounds": [good, possible],
        "inputs": details,
    }


def joint(limits, candidates, exhaustive=False):
    """A common solution must meet every inclusive integer cost limit."""
    if (
        not isinstance(limits, list)
        or not limits
        or any(type(v) is not int or v < 0 for v in limits)
    ):
        raise ValueError("Supply one nonnegative integer limit per objective")
    if (
        not isinstance(candidates, list)
        or not candidates
        or type(exhaustive) is not bool
    ):
        raise ValueError("Provide candidate vectors and a boolean exhaustive flag")
    winners = []
    met = set()
    for i, row in enumerate(candidates):
        if not isinstance(row, list) or len(row) != len(limits):
            raise ValueError("Wrong number of objectives")
        hits = {j for j, c in enumerate(row) if integer(c) <= limits[j]}
        met.update(hits)
        if len(hits) == len(limits):
            winners.append(i)
    status = "feasible" if winners else "blocked" if exhaustive else "unresolved"
    return {
        "status": status,
        "witness_indices": winners,
        "all_individually_met": len(met) == len(limits),
    }
