"""Plan independent matched pairs for the two-sided exact discordance test."""

import json
from math import floor, fsum
from pathlib import Path

from live.analysis import allocation, contrast, read

ROOT = Path(__file__).resolve().parents[1]


def advance(d, k, p, cdf, mass, increase):
    """One more Bernoulli draw, moving the lower rejection boundary by zero or one."""
    if increase:
        return cdf + mass * p * (d - k) / (k + 1), mass * p * (d + 1) / (k + 1)
    return cdf - p * mass, mass * (1 - p) * (d + 1) / (d + 1 - k)


def conditional(limit, alpha, theta):
    if not (0 < theta < 1 and 0 < alpha < 1 and limit >= 0):
        raise ValueError("Check direction, significance level and count")
    d = 1
    while 2 ** (1 - d) > alpha:
        d += 1
    if limit < d:
        return [0.0] * (limit + 1)
    k = 0
    probs = (0.5, theta, 1 - theta)
    states = [((1 - p) ** d, (1 - p) ** d) for p in probs]
    out = [0.0] * d
    while d <= limit:
        out.append(states[1][0] + states[2][0])
        up = advance(d, k, 0.5, *states[0], True)[0] <= alpha / 2
        states = [
            advance(d, k, p, *state, up) for p, state in zip(probs, states, strict=True)
        ]
        k += up
        d += 1
    return out


def mixture(n, q, powers):
    """Sum binomial weights relative to the mode to avoid numerical underflow."""
    if not 0 < q < 1 or not 0 <= n < len(powers):
        raise ValueError("Check discordance and number of pairs")
    mode = floor((n + 1) * q)
    weights = [1.0]
    terms = [powers[mode]]
    for step in (-1, 1):
        weight = 1.0
        odds = q / (1 - q) if step == 1 else (1 - q) / q
        j = mode
        while 0 <= j + step <= n:
            weight *= odds * ((n - j) / (j + 1) if step == 1 else j / (n - j + 1))
            j += step
            if weight < 1e-20:
                break
            weights.append(weight)
            terms.append(weight * powers[j])
    return fsum(terms) / fsum(weights)


def plan(q, delta, alpha, current, *, stride=32, scale=1):
    if not 0 < delta < q < 1:
        raise ValueError("Require 0 < absolute effect < discordance < 1")
    limit = stride * (int(8 / (stride * delta**2)) + 10)
    powers = conditional(max(limit, current), alpha, (1 + delta / q) / 2)
    result = {"current_power": round(mixture(current, q, powers), 9)}
    for n in range(stride, limit + 1, stride):
        power = mixture(n, q, powers)
        for goal in (80, 90):
            if power >= goal / 100 and str(goal) not in result:
                result[str(goal)] = {"pairs": n * scale, "power": round(power, 9)}
        if "90" in result:
            return result
    raise ValueError("Planning grid exhausted")


def scenarios():
    pairs = allocation(read(ROOT / "live/measures.json"))
    live = contrast(pairs.values())
    packing = contrast([p for (name, _), p in pairs.items() if name.startswith("bpp")])
    assert packing["n"] * 2 == live["n"]
    assert (
        packing["positive"] + packing["negative"] == live["positive"] + live["negative"]
    )
    menu = read(ROOT / "decision/summary.json")["overall"]
    pv = menu["pass_neutral"]
    return {
        "live": (live["positive"] + live["negative"], live["n"]),
        "menu": (pv["positive"] + pv["negative"], menu["n"]),
        "quarter": (24, 96),
        "half": (48, 96),
    }


def report():
    out = {}
    for name, (d, n) in scenarios().items():
        out[name] = {"discordant": d, "pairs": n}
        for label, alpha in (("single", 0.05), ("three", 0.05 / 3)):
            out[name][label] = {
                str(points): plan(d / n, points / 100, alpha, n)
                for points in (1, 2, 3, 5, 8, 10)
            }
    d, n = scenarios()["live"]
    out["fixed_mix"] = {
        "packing_pairs": n // 2,
        "routing_pairs": n // 2,
        "packing_discordant": d,
    }
    for label, alpha in (("single", 0.05), ("three", 0.05 / 3)):
        out["fixed_mix"][label] = {
            str(p): plan(2 * d / n, 2 * p / 100, alpha, n // 2, stride=16, scale=2)
            for p in (1, 2, 3, 5, 8, 10)
        }
    return out


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
