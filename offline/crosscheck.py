"""Optional independent SciPy verification of the saved planning table."""

import json
from pathlib import Path

import numpy as np
from scipy.stats import binom


def check():
    saved = json.loads(Path(__file__).with_name("power.json").read_text())
    checked = 0
    for level, alpha in (("single", 0.05), ("three", 0.05 / 3)):
        limit = max(
            row["90"]["pairs"] for s in saved.values() for row in s[level].values()
        )
        d = np.arange(limit + 1)
        k = binom.ppf(alpha / 2, d, 0.5).astype(int)
        k -= binom.cdf(k, d, 0.5) > alpha / 2
        assert np.all(binom.cdf(k, d, 0.5) <= alpha / 2)
        assert np.all(binom.cdf(k + 1, d, 0.5) > alpha / 2)
        for name, scenario in saved.items():
            fixed = name == "fixed_mix"
            scale = 2 if fixed else 1
            n = scenario["packing_pairs"] if fixed else scenario["pairs"]
            q = (
                scenario["packing_discordant"] if fixed else scenario["discordant"]
            ) / n
            for points, plan in scenario[level].items():
                p = (1 + scale * int(points) / (100 * q)) / 2
                conditional = binom.cdf(k, d, p) + binom.sf(d - k - 1, d, p)
                assert abs(prob(n, d, q, conditional) - plan["current_power"]) < 1e-8
                remaining = [80, 90]
                for total in range(32, plan["90"]["pairs"] + 1, 32):
                    power = prob(total // scale, d, q, conditional)
                    while remaining and power >= remaining[0] / 100:
                        row = plan[str(remaining.pop(0))]
                        assert (
                            row["pairs"] == total and abs(power - row["power"]) < 1e-8
                        )
                assert not remaining
                checked += 1
    return checked


def prob(n, d, q, conditional):
    lo, hi = map(int, binom.interval(1 - 1e-14, n, q))
    s = slice(lo, hi + 1)
    return float(np.sum(conditional[s] * binom.pmf(d[s], n, q)))


if __name__ == "__main__":
    assert __debug__
    print(check(), "scenarios matched SciPy")
