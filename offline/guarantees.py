"""Certify an attainable improvement and compute the smallest additive relaxation."""

import json
from fractions import Fraction
from math import floor

from thresholds.model import integer, ratio
from thresholds.validate import datasets


def certificate(g, witness, error=0):
    """Return the tightest inclusive reported-cost ceiling and its true cost bound."""
    integer(g)
    integer(witness)
    error = ratio(error)
    if not 0 <= error < 1:
        raise ValueError("Expected a fractional error in [0,1)")
    ceiling = witness * (1 + error)
    true_limit = floor(ceiling / (1 - error))
    return ceiling, g - true_limit


def repair(g, witness, margin="1/20"):
    """Best uniform additive guarantee for all references M <= R <= G."""
    integer(g)
    integer(witness)
    margin = ratio(margin)
    if not 0 < margin < 1:
        raise ValueError("Expected a positive margin below one")
    if witness >= g:
        return None
    return min(margin, Fraction(g - witness, g))


def panel_margin(rows, k, margin="1/20"):
    if not 1 <= integer(k) <= len(rows):
        raise ValueError("Require between one and all inputs")
    limits = [repair(r["greedy"], r["candidate"], margin) for r in rows]
    ordered = sorted((x for x in limits if x is not None), reverse=True)
    return ordered[k - 1] if len(ordered) >= k else None


def evaluate(rows):
    sets = list(zip(*[iter(rows)] * 5, strict=True))
    margins = [repair(r["greedy"], r["candidate"]) for r in rows]
    out = {
        "witnesses_below_five_but_positive": sum(
            x is not None and x < Fraction(1, 20) for x in margins
        ),
        "no_strict_witness": margins.count(None),
        "proven_ties": sum(r.get("lower") == r["greedy"] for r in rows),
    }
    for k in (4, 5):
        targets = [panel_margin(s, k) for s in sets]
        positive = [v for v in targets if v is not None]
        out[str(k)] = {
            "smallest_certified_margin": str(min(positive)) if positive else None,
            "original": targets.count(Fraction(1, 20)),
            "repaired": sum(x is not None and x < Fraction(1, 20) for x in targets),
            "abstain": targets.count(None),
            "noise": {},
        }
        for bp in (0, 10, 25, 50, 100, 200):
            certified = 0
            for panel in sets:
                gains = [
                    certificate(r["greedy"], r["candidate"], Fraction(bp, 10000))[1]
                    for r in panel
                ]
                certified += sum(x > 0 for x in gains) >= k
            out[str(k)]["noise"][str(bp)] = certified
        assert out[str(k)]["noise"]["0"] == len(sets) - targets.count(None)
    return out


def report():
    _, series = datasets()
    return {name: evaluate(rows) for name, rows in series.items()}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
