"""Enumerate compatible potential outcomes for complete binary endpoints."""

from functools import lru_cache
from math import comb

from .free import inputs, margin


def feasible(n, m, a, b, t, c, k):
    # k would succeed either way. z of those k received the offer.
    never = n - t - c + k
    return max(0, a - t + k, k - b, a + c - b - m) <= min(
        k, a, c - b, never + a + c - b - m
    )


@lru_cache(maxsize=4000)
def prefix(k, never, r):
    start = max(0, r - never)
    stop = min(k, r)
    out = [0]
    for z in range(start, stop + 1):
        out.append(out[-1] + comb(k, z) * comb(never, r - z))
    return start, out


def tail(n, m, a, b, t, c, k):
    """Count assignments at least as far from the schedule mean as observed."""
    offset = m * (n - m) * (t - c)
    gap = abs(n * ((n - m) * a - m * b) - offset)
    if gap == 0:
        return comb(n, m)
    never = n - t - c + k
    count = 0
    up = [comb(t - k, u) for u in range(t - k + 1)]
    down = [comb(c - k, v) for v in range(c - k + 1)]
    for u, h in enumerate(up):
        for v, g in enumerate(down):
            r = m - u - v
            if r < 0 or r > never + k:
                continue
            start, cs = prefix(k, never, r)
            base = n * ((n - m) * u + m * (v - c) + n * start) - offset
            left = (-gap - base) // (n * n) + 1
            right = (gap - base - 1) // (n * n) + 1
            size = len(cs) - 1
            count += (
                h
                * g
                * (cs[min(size, max(0, left))] + cs[-1] - cs[min(size, max(0, right))])
            )
    return count


def compatible(n, m, a, b, denominator):
    # Reserve one tenth of alpha for the simultaneous nuisance region.
    lo, hi = margin(n, m, a, 40 * denominator)
    low, high = margin(n, n - m, b, 40 * denominator)
    return lo, hi, low, high


def interval(n, m, a, b, denominator=20):
    lo, hi, low, high = compatible(n, m, a, b, denominator)
    ways = comb(n, m)

    def search(direction):
        checked = 0
        for delta in sorted(range(lo - high, hi - low + 1), reverse=direction > 0):
            for t in range(max(lo, low + delta), min(hi, high + delta) + 1):
                c = t - delta
                for k in range(min(t, c), max(0, t + c - n) - 1, -1):
                    if not feasible(n, m, a, b, t, c, k):
                        continue
                    checked += 1
                    total = tail(n, m, a, b, t, c, k)
                    if total * 10 * denominator > 9 * ways:
                        return {
                            "delta": delta,
                            "points": 100 * delta / n,
                            "offer_total": t,
                            "control_total": c,
                            "both": k,
                            "tail_count": total,
                            "checked": checked,
                        }
        raise ValueError("Empty confidence set")

    return {
        "n": n,
        "m": m,
        "a": a,
        "b": b,
        "assignment_count": ways,
        "alpha_denominator": denominator,
        "lower": search(-1),
        "upper": search(1),
    }


def report():
    data = inputs()
    result = {}
    for group, rows in [
        ("replication", data[:103]),
        ("confirm", data[103:]),
        ("sol", [r for r in data if r[1] == "sol"]),
        ("combined", data),
    ]:
        m = sum(r[3] for r in rows)
        a = sum(r[4] for r in rows if r[3])
        b = sum(r[4] for r in rows if not r[3])
        result[group] = {
            label: interval(len(rows), m, a, b, d)
            for label, d in [("pointwise", 20), ("family", 160)]
        }
    return result
