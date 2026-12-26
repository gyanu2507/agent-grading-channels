from fractions import Fraction
from itertools import product

from . import analysis, clocks


def test_direct_capital():
    for n in range(14):
        for s in range(n + 1):
            reference = (
                sum(
                    Fraction(b, 10) ** s * Fraction(20 - b, 10) ** (n - s)
                    for b in range(11, 20)
                )
                / 9
            )
            assert analysis.capital(s, n - s) == reference


def test_deletion_by_enumeration():
    for n in range(1, 9):
        for hits in range(n + 1):
            path = [1] * hits + [0] * (n - hits)
            for k in range(n + 1):
                possible = [
                    analysis.capital(sum(keep), len(keep) - sum(keep))
                    for mask in product([0, 1], repeat=n)
                    if sum(mask) <= k
                    for keep in [[x for x, d in zip(path, mask, strict=True) if not d]]
                ]
                assert min(possible) == analysis.capital(max(0, hits - k), n - hits)


def worst_crossing(horizon, threshold):
    # An adversary can pick any of the four response types after seeing the past.
    from functools import lru_cache

    @lru_cache(None)
    def solve(t, wins, both):
        if analysis.capital(wins - both, t - wins) >= threshold:
            return Fraction(1)
        if t >= horizon:
            return Fraction(0)
        return max(
            sum(solve(t + 1, wins + x, both + a * b) for x in (a, b)) / 2
            for a, b in product((0, 1), repeat=2)
        )

    return solve(0, 0, 0)


def test_adaptive_error():
    for threshold in (2, 5, 20, 840):
        chance = worst_crossing(22, threshold)
        assert 0 < chance <= Fraction(1, threshold)


def test_greedy_schedule():
    rows = [
        (1, ("a",), 0, 5, 0.5, 6),
        (2, ("b",), 1.5, 9, 1.9, 10),
        (7, ("c",), 6, 8, 6.5, 9),
        (13, ("d",), 11, 14, 12, 15),
    ]
    full = clocks.schedule(rows)
    assert analysis.select(full, 1) == [("a",), ("c",), ("d",)]
    assert analysis.select(clocks.schedule(rows, True), 1) == [("a",), ("d",)]
    for gap in range(3):
        for length in range(1, len(rows) + 1):
            prefix = clocks.schedule(rows[:length])
            assert analysis.select(prefix, gap) == [
                k
                for k in analysis.select(full, gap)
                if k in [r[1] for r in rows[:length]]
            ]


def test_every_schedule_and_threshold():
    d = analysis.report()
    count = 0
    for cohort in d["tables"].values():
        for endpoints in cohort.values():
            for a in endpoints.values():
                count += 1
                n, s = a["n"], a["wins"]
                assert n == sum(x[1] for x in a["cells"])
                assert s == sum(x[0] for x in a["cells"])
                for level, lim in [(20, a["individual"]), (840, a["simultaneous"])]:
                    assert analysis.capital(s - lim, n - s) < level
                    if lim:
                        assert analysis.capital(s - lim + 1, n - s) >= level
                if "errors" in a:
                    assert a["errors"] == sorted(a["errors"], reverse=True)
    assert count == d["comparisons"] == 42


def test_schedule_errors_by_enumeration(monkeypatch):
    # Short schedules never reach 840. Use a smaller threshold to check pruning.
    lower = analysis.lower
    monkeypatch.setattr(
        analysis, "lower", lambda n, s, family: lower(n, s, Fraction(1, 8))
    )
    blocked = [[], [0], [1], [], [3], [3, 4], [5], [], [7], []]
    hits = [1, 0, 1, 1, 0, 1, 1, 1, 0, 1]
    allowed = {(1, 0), (3, 2), (6, 4)}
    ref = [[100] * 3 for _ in range(3)]
    alt = 100
    for path in product((0, 1), repeat=len(hits) - 1):
        errors = set()
        selected = [0]
        for i, keep in enumerate(path, 1):
            last = selected[-1]
            if keep != (last not in blocked[i]):
                errors.add((i, last))
            if keep:
                selected.append(i)
        n, wins = len(selected), sum(hits[i] for i in selected)
        if errors <= allowed:
            alt = min(alt, analysis.lower(n, wins, 42))
        for cost in range(len(errors), 3):
            for flips in range(3):
                ref[cost][flips] = min(
                    ref[cost][flips], analysis.lower(n, max(0, wins - flips), 42)
                )
    assert analysis.stress(blocked, hits, 2) == ref
    assert analysis.stress(blocked, hits, 0, allowed) == [[alt]]
    assert ref[0][0] > ref[2][2]


def test_published_clock_envelopes():
    original = analysis.report()["tables"]["file"]
    for gap, metrics in analysis.sensitivity().items():
        for metric, result in metrics.items():
            base = original[gap][metric]["simultaneous"]
            assert result["errors"][0][0] == base
            assert result["bracket"] <= base
            values = list(result["relative_ms"].values())
            assert values[0] == base and values == sorted(values, reverse=True)
