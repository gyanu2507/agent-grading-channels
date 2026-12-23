"""Operating characteristics of the primary paired test under independent pairs."""

import json
import random
from math import comb, fsum


def rejection_prob(pplus, pminus, n=384):
    pd = pplus + pminus
    theta = pplus / pd
    total = []
    critical = []
    for d in range(n + 1):
        tail = 0
        for k in range(d // 2 + 1):
            tail += comb(d, k)
            if 40 * tail > 2**d:
                break
        critical.append(k - 1)
        if k:
            conditional = fsum(
                comb(d, j)
                * (
                    theta**j * (1 - theta) ** (d - j)
                    + (1 - theta) ** j * theta ** (d - j)
                )
                for j in range(k)
            )
            total.append(comb(n, d) * pd**d * (1 - pd) ** (n - d) * conditional)
    return fsum(total), critical


def plan(seed=23122026, simulations=10000):
    rng = random.Random(seed)
    output = []
    for p, q in (
        (0.50, 0.50),
        (0.50, 0.60),
        (0.50, 0.61),
        (0.20, 0.30),
        (0.80, 0.90),
        (0.95, 0.99),
    ):
        plus = q * (1 - p)
        minus = p * (1 - q)
        power, critical = rejection_prob(plus, minus)
        rejects = 0
        for _ in range(simulations):
            d = rng.binomialvariate(384, plus + minus)
            a = rng.binomialvariate(d, plus / (plus + minus))
            rejects += min(a, d - a) <= critical[d]
        output.append(
            {"control": p, "pass": q, "exact": power, "mc": rejects / simulations}
        )
    return output


if __name__ == "__main__":
    print(json.dumps(plan(), indent=2))
