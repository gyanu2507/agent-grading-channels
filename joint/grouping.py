"""Exact conditional distributions on the original five-slot groups."""

import json
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path

CAL = Path(__file__).resolve().parents[1] / "calibration"


def data():
    rows = list(map(json.loads, (CAL / "streams.jsonl").read_text().splitlines()))
    cert = json.loads((CAL / "proof.json").read_text())
    for r in rows:
        r["ok"] = cert[r["family"] + "/" + r["name"]]["feasible"]
        assert r["ok"] == (20 * r["upper"] <= 19 * r["g"])
        assert r["ok"] or 20 * r["lower"] > 19 * r["g"]
    return rows


def grid_check():
    from calibration.proof import jobs

    ans = {}
    for f in ["wt40", "wt50"]:
        series = []
        for i in range(25):
            cases = [jobs(f, str(5 * i + j)) for j in range(1, 6)]
            low = min(F(min(d), sum(p)) for p, _, d in cases)
            high = max(F(max(d), sum(p)) for p, _, d in cases)
            zero = F(sum(d.count(0) for p, _, d in cases), 5 * int(f[2:]))

            def error(r, t, low=low, high=high, zero=zero):
                a = F(10 - 2 * t - r, 10)
                b = F(10 - 2 * t + r, 10)
                return (
                    (max(a, 0) - low) ** 2
                    + (b - high) ** 2
                    + (max(-a, 0) / (b - a) - zero) ** 2
                )

            ranked = sorted(
                (error(r, t), r, t) for r, t in product(range(1, 6), repeat=2)
            )
            _, r, t = ranked[0]
            assert all(
                min(d) * 10 >= (10 - 2 * (i % 5 + 1) - (i // 5 + 1)) * sum(p) - 10
                and max(d) * 10 <= (10 - 2 * (i % 5 + 1) + (i // 5 + 1)) * sum(p) + 10
                for p, _, d in cases
            )
            series.append(
                [
                    i + 1,
                    float(low),
                    float(high),
                    float(zero),
                    r,
                    t,
                    ranked[0][0] < ranked[1][0],
                ]
            )
        ans[f] = series
    return ans


def conditional(slots, good, k):
    # Fixed positions are known failures. Free slots contain exactly good passes.
    n = sum(slots)
    dp = {(0, 0): 1}
    left = n
    for available in slots:
        left -= available
        nxt = Counter()
        for (used, wins), mass in dp.items():
            for x in range(max(0, good - used - left), min(available, good - used) + 1):
                nxt[used + x, wins + (x >= k)] += mass * comb(available, x)
        dp = nxt
    assert sum(dp.values()) == comb(n, good)
    return {w: F(c, comb(n, good)) for (u, w), c in dp.items() if u == good}


def evaluate(rows, k, by, freeze):
    blocks = defaultdict(list)
    for j in range(0, len(rows), 5):
        group = rows[j : j + 5]
        family = group[0]["family"]
        assert len(group) == 5 and all(r["family"] == family for r in group)
        key = 0
        if family.startswith("wt"):
            pos = (int(group[0]["name"]) - 1) // 5
            assert [int(v["name"]) for v in group] == list(
                range(pos * 5 + 1, pos * 5 + 6)
            )
            key = {"series": 0, "range": pos // 5, "tardiness": pos % 5, "cell": pos}[
                by
            ]
        fixed = sum(
            family.startswith("wt")
            and (
                freeze == "zero"
                and r["g"] == 1
                or freeze == "optimum"
                and r["g"] == r["lower"]
            )
            for r in group
        )
        blocks[family, key].append((5 - fixed, sum(r["ok"] for r in group)))
    pdf = {0: F(1)}
    actual = 0
    for block in blocks.values():
        actual += sum(x >= k for _, x in block)
        cond = conditional([s for s, _ in block], sum(x for _, x in block), k)
        nxt = Counter()
        for a, p in pdf.items():
            for b, q in cond.items():
                nxt[a + b] += p * q
        pdf = nxt
    assert sum(pdf.values()) == 1 and pdf[actual] > 0
    mean = sum(x * p for x, p in pdf.items())
    return {
        "observed": actual,
        "mean": float(mean),
        "exact_mean": str(mean),
        "at_least_observed": float(sum(p for x, p in pdf.items() if x >= actual)),
        "pmf": {str(x): str(p) for x, p in pdf.items()},
    }


def main(rows):
    result = {}
    for k in (4, 5):
        d = {
            by + "_" + fr: evaluate(rows, k, by, fr)
            for by, fr in product(
                ("series", "range", "tardiness", "cell"), ("none", "zero", "optimum")
            )
        }
        base = d["series_none"]["mean"]
        d["zero_gap_fraction"] = (d["series_zero"]["mean"] - base) / (
            d["series_none"]["observed"] - base
        )
        result[str(k)] = d
    return result


if __name__ == "__main__":
    print(json.dumps(main(data()), indent=2, sort_keys=True))
