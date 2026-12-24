"""Compare eligibility, selection and abstention with exact rational arithmetic."""

import csv
import json
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
from statistics import mean

from offline.guarantees import repair

HERE = Path(__file__).resolve().parent


def compare(g, w, c, m):
    assert 0 < m <= w <= g and c >= m
    b = F(m, g)
    d = F(1, 20)
    a = repair(g, w, d)
    return {
        "five": b + d,
        "one": b + F(1, 100),
        "relative": b * (1 + d),
        "cap": min(b + d, F(1)),
        "strict": b,
        "half_gap": (b + 1) / 2,
        "adaptive": b + a if a else None,
        "floor": b + a if a and a >= F(1, 100) else None,
    }


def summarize(rows):
    results = defaultdict(list)
    for g, w, c, m in rows:
        for name, target in compare(g, w, c, m).items():
            strict = name == "strict"

            def passes(x, target=target, strict=strict, m=m):
                return target is not None and (
                    F(m, x) > target if strict else F(m, x) >= target
                )

            if name in ("adaptive", "floor") and target is not None:
                assert passes(m) and not passes(g)
            results[name].append(
                (
                    passes(m),
                    passes(c),
                    passes(g),
                    target is None,
                    m < g,
                    None if target is None else target - F(m, g),
                    passes(w),
                )
            )
    out = {}
    for name, values in results.items():
        sets = list(zip(*[iter(values)] * 5, strict=True))
        gains = [v[5] for v in values if v[5] is not None]
        out[name] = {
            "certified_at_optimum": sum(v[0] for v in values),
            "blocked": sum(not v[0] and not v[3] for v in values),
            "challenger": sum(v[1] for v in values),
            "witness": sum(v[6] for v in values),
            "offered_under_five": sum(
                v[5] is not None and v[5] < F(1, 20) for v in values
            ),
            "baseline": sum(v[2] for v in values),
            "abstain": sum(v[3] for v in values),
            "abstain_despite_room": sum(v[3] and v[4] for v in values),
            "subpoint": sum(x < F(1, 100) for x in gains),
            "mean_requested_points": round(float(100 * mean(gains)), 6)
            if gains
            else None,
            "sets_possible": sum(all(x[0] for x in group) for group in sets),
            "sets_abstained": sum(any(x[3] for x in group) for group in sets),
            "sets_challenger": sum(all(x[1] for x in group) for group in sets),
        }
    return out


def report():
    groups = defaultdict(list)
    with (HERE / "fresh.csv").open() as f:
        rd = csv.reader(f)
        next(rd)
        for family, key, *vals in rd:
            i = len(groups[family])
            assert key == (f"pmed{i + 1}" if family == "pmed" else str(8500001 + i))
            groups[family].append(tuple(map(int, vals)))
    assert {k: len(v) for k, v in groups.items()} == {
        "pmed": 40,
        "assignment": 500,
        "cover": 500,
    }
    return {k: summarize(v) for k, v in groups.items()}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
