"""Arithmetic decomposition of first-trigger rates on two fixed corpora."""

from collections import Counter
from fractions import Fraction as F

from .analysis import zero_triggers


def conditional(data, equal_issue=False, omit_twins=False):
    records = [
        r for r in data["rows"] if not (omit_twins and r[0].startswith("gpt-5.2-"))
    ]
    triggered = zero_triggers(
        [[*r[:-1], [e for e in r[-1] if not e[6]]] for r in records]
    )
    per_issue = Counter(r[2] for r, _ in triggered)
    mass = Counter()
    bad = Counter()
    for r, e in triggered:
        w = F(1, per_issue[r[2]] if equal_issue else 1)
        mass[e[2]] += w
        if e[1] == "f0":
            bad[e[2]] += w
    return {k: (v / mass.total(), bad[k] / v) for k, v in mass.items()}


def decompose(a, b):
    assert set(a) == set(b)

    def cross(x, y):
        return sum(x[k][0] * y[k][1] for k in sorted(x))

    aa, ab, ba, bb = cross(a, a), cross(a, b), cross(b, a), cross(b, b)
    mix = ((aa - ba) + (ab - bb)) / 2
    rates = ((aa - ab) + (ba - bb)) / 2
    assert mix + rates == aa - bb
    return {
        key: float(x * 100)
        for key, x in [
            ("verified", aa),
            ("smith", bb),
            ("verified_mix_smith_rates", ab),
            ("smith_mix_verified_rates", ba),
            ("gap", aa - bb),
            ("mix", mix),
            ("within", rates),
        ]
    }


def report(a, b):
    return {
        label: decompose(conditional(a, equal, omit), conditional(b, equal, omit))
        for label, equal, omit in [
            ("records", False, False),
            ("no_twins", False, True),
            ("equal_issue", True, False),
            ("equal_issue_no_twins", True, True),
        ]
    }
