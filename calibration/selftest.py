"""Exhaustive small-instance checks for the portable grader."""

import itertools as it
import unittest
from fractions import Fraction as F

if __package__:
    from .gate import bounds, grouping, panel, partitions
else:
    from gate import bounds, grouping, panel, partitions


class TestGate(unittest.TestCase):
    def test_ratio(self):
        for l, u, g in it.combinations_with_replacement(range(1, 8), 3):
            for e in (F(0), F(1, 10), F(1, 2)):
                gains = [
                    1 / (1 + x) - min(1, F(m, g) / (1 + y))
                    for m in range(l, u + 1)
                    for x, y in it.product([-e, e], repeat=2)
                ]
                self.assertEqual(
                    bounds(
                        {
                            "mode": "ratio",
                            "lower": l,
                            "upper": u,
                            "baseline": g,
                            "error": e,
                        }
                    ),
                    (min(gains), max(gains)),
                )

    def test_ties(self):
        rows = [{"lower": 1, "upper": 1, "target": "0.95"}]
        self.assertEqual(panel(rows, 1, "1/20")["status"], "feasible")
        self.assertEqual(panel(rows, 1, "1/20", True)["status"], "blocked")
        rows = [{"mode": "loss", "lower": 7, "upper": 9, "target": 10, "error": 2}]
        self.assertEqual(panel(rows, 1)["status"], "unresolved")

    def test_groups(self):
        for n, b in [(6, 2), (6, 3), (8, 4), (10, 5)]:
            for k in range(1, b + 1):
                for r in range(n + 1):
                    outcomes = [
                        sum(
                            sum(j in chosen for j in range(i, i + b)) >= k
                            for i in range(0, n, b)
                        )
                        for chosen in it.combinations(range(n), r)
                    ]
                    result = grouping(n, r, r, b, k)
                    self.assertEqual(
                        [min(outcomes), max(outcomes)], [result["min"], result["max"]]
                    )
                    self.assertEqual(
                        F(sum(outcomes), len(outcomes)),
                        F(result["uniform_expected"][0]),
                    )

    def test_corruption(self):
        for cases in it.product([(0, 0), (0, 1), (1, 1)], repeat=4):
            rows = [{"lower": a, "upper": b, "target": 1} for a, b in cases]
            for budget, k in it.product(range(3), (1, 2)):
                totals = []
                for actual in it.product((0, 1), repeat=4):
                    if (
                        sum(not a <= v <= b for (a, b), v in zip(cases, actual))
                        <= budget
                    ):
                        totals.append(
                            int(sum(actual[:2]) >= k) + int(sum(actual[2:]) >= k)
                        )
                answer = partitions(rows, 2, k, corrupt=budget)
                self.assertEqual(
                    [min(totals), max(totals)],
                    [answer["ordered_min"], answer["ordered_max"]],
                )

    def test_invalid(self):
        for r in (
            {"lower": False, "upper": 1, "target": 1},
            {"lower": 2, "upper": 1, "target": 0},
            {"lower": 1, "upper": 1, "baseline": 1, "mode": "ratio", "error": 1},
        ):
            with self.assertRaises(ValueError):
                bounds(r)


if __name__ == "__main__":
    unittest.main()
