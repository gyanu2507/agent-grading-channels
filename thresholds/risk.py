"""Risk of drawing a panel with fewer attainable inputs than required."""

from fractions import Fraction
from math import comb

from .model import integer, ratio, requirement


def _upper(probabilities, event_count):
    # Remove j events. At least event_count - j others must still occur.
    remaining = sum(probabilities)
    bound = Fraction(1)
    for j, p in enumerate(sorted(probabilities, reverse=True)[:event_count]):
        bound = min(bound, remaining / (event_count - j))
        remaining -= p
    return bound


def risk(probabilities, required=None):
    """Each marginal is the probability an input is blocked."""
    if not isinstance(probabilities, list):
        raise TypeError("Provide a list of marginal probabilities")
    n = len(probabilities)
    k = requirement(n, required)
    threshold = n - k + 1
    q = [ratio(x) for x in probabilities]
    if any(x < 0 or x > 1 for x in q):
        raise ValueError("Marginal probabilities must lie in [0,1]")
    # Track just enough of the distribution to calculate the chosen tail.
    probs = [Fraction(1)] + [Fraction(0)] * threshold
    for p in q:
        probs[-1] += p * probs[-2]
        for j in range(threshold - 1, 0, -1):
            probs[j] += p * (probs[j - 1] - probs[j])
        probs[0] *= 1 - p
    return {
        "independent": probs[-1],
        "arbitrary_dependence": [
            1 - _upper([1 - p for p in q], k),
            _upper(q, threshold),
        ],
    }


def finite(population, blocked, size, required=None):
    """Exact risk under uniform sampling of a fixed set without replacement."""
    if (
        integer(size) > integer(population)
        or type(blocked) is not int
        or not 0 <= blocked <= population
    ):
        raise ValueError("Inconsistent population, blocked count or sample size")
    k = requirement(size, required)
    mass = sum(
        comb(blocked, j) * comb(population - blocked, size - j)
        for j in range(
            max(size - k + 1, size + blocked - population), min(size, blocked) + 1
        )
    )
    return {"without_replacement": Fraction(mass, comb(population, size))}
