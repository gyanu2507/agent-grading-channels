"""Exact variation in coverage under uniform random partitions within families."""

import json
import math
from fractions import Fraction as F
from math import comb

from .transitions import report as pairs


def moments(n, a, b, h, k):
    """Mean counts and variance of B minus A. h is the overlap in eligible inputs."""
    assert n % k == 0 and 0 <= h <= min(a, b) and a + b - h <= n
    m = n // k

    def p(x):
        return F(comb(x, k), comb(n, k))

    def joint(x, y, i):
        same = m * p(i)
        if m == 1:
            return same
        ways = sum(
            comb(i, r) * comb(x - i, k - r) * comb(y - r, k)
            for r in range(min(k, i) + 1)
        )
        return same + m * (m - 1) * F(ways, comb(n, k) * comb(n - k, k))

    fixed, adaptive = m * p(a), m * p(b)
    second = joint(a, a, a) + joint(b, b, b) - 2 * joint(a, b, h)
    variance = second - (adaptive - fixed) ** 2
    assert variance >= 0
    return fixed, adaptive, variance


def report():
    families = pairs()
    out = {}
    for floor in range(6):
        rows = {}
        for name, report in families.items():
            d = report["1"][str(floor)]
            h = d["both"]
            n = h + d["fixed_only"] + d["adaptive_only"] + d["neither"]
            rows[name] = moments(n, h + d["fixed_only"], h + d["adaptive_only"], h, 5)
        rows["pooled"] = tuple(map(sum, zip(*rows.values(), strict=True)))
        out[str(floor)] = {
            name: {
                "fixed": float(a),
                "adaptive": float(b),
                "difference": float(b - a),
                "partition_sd": math.sqrt(v),
            }
            for name, (a, b, v) in rows.items()
        }
    return out


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
