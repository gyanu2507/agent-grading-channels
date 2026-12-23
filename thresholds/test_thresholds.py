"""Independent decision and probability checks using finite examples."""

import json
import subprocess
import sys
import unittest
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, product
from math import comb, prod
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from . import Rule, check, finite, joint, panel, risk, validate
from .bundle import build

ROOT = Path(__file__).resolve().parents[1]


def enumerate_ratios(greedy, reference, lower, candidate, rule):
    """Score every compatible world directly, including measurement extrema."""
    values = []
    for m in range(lower, candidate + 1):
        for g in range(greedy[0], greedy[1] + 1):
            if m > g:
                continue
            if reference == "optimal":
                refs = [m]
            elif reference == "no_worse":
                refs = range(m, g + 1)
            elif reference == "any":
                refs = range(m, 40)
            else:
                refs = range(max(m, reference[0]), reference[1] + 1)
            for r in refs:
                baseline = min(1, Fraction(r, g))
                target = rule.amount
                if rule.mode == "additive":
                    target += baseline
                elif rule.mode == "relative":
                    target = baseline * (1 + target)
                if rule.cap is not None:
                    target = min(target, rule.cap)
                for change in (-rule.error, rule.error):
                    values.append(Fraction(r, m) / (1 + change) / target)
    return min(values), max(values)


class Certificates(unittest.TestCase):
    def test_intervals(self):
        intervals = [(1, 1), (1, 3), (2, 4), (4, 4)]
        rules = [
            Rule(),
            Rule("relative", "1/4", error="1/5"),
            Rule("absolute", "7/6", error="1/8"),
            Rule(amount=0, strict=True),
            Rule(cap=1),
            Rule(amount="1/5", cap="2/3", strict=True),
        ]
        for g, r, lo, c, rule in product(
            intervals, [*intervals, "optimal", "no_worse", "any"], (1, 2), (2, 4), rules
        ):
            if g[1] < lo or (isinstance(r, tuple) and r[1] < lo):
                with self.assertRaises(ValueError):
                    check(g, r, lo, c, rule=rule)
                continue
            worst, best = enumerate_ratios(g, r, lo, c, rule)
            report = check(g, r, lo, c, rule=rule)
            self.assertEqual(
                report["budget_ratios"], [worst, None if r == "any" else best]
            )
            pass_low = worst > 1 if rule.strict else worst >= 1
            pass_high = best > 1 if rule.strict else best >= 1
            expected = (
                "feasible" if pass_low else "unresolved" if pass_high else "blocked"
            )
            self.assertEqual(report["status"], expected)

    def test_sharp_boundaries(self):
        for g in range(1, 50):
            for m in range(1, g + 1):
                scores = [
                    Fraction(r, m) >= Fraction(r, g) + Fraction(1, 20)
                    for r in range(m, g + 1)
                ]
                label = (
                    "feasible"
                    if all(scores)
                    else "unresolved"
                    if any(scores)
                    else "blocked"
                )
                self.assertEqual(check(g, "no_worse", m, m)["status"], label)
                self.assertEqual(all(scores), 20 * m <= 19 * g)
                self.assertEqual(any(scores), 21 * m <= 20 * g)
                self.assertEqual(
                    check(g, "optimal", m, m, rule=Rule("relative"))["status"]
                    == "feasible",
                    any(scores),
                )
        for g, r in [(20, 19), (21, 21), (1, 1)]:
            self.assertEqual(
                check(g, r)["max_cost"],
                check(g, r, rule=Rule(strict=True))["max_cost"] + int(g > 1),
            )
        self.assertEqual(check(21, 21, 20)["max_cost"], 20)
        self.assertEqual(check(20, 19, 19)["max_cost"], 19)
        self.assertEqual(check(1, "no_worse", 1)["status"], "blocked")
        self.assertEqual(check(20, 20, 20, rule=Rule(cap=1))["status"], "feasible")
        self.assertEqual(
            check(20, 20, 20, rule=Rule(cap=1, strict=True))["status"], "blocked"
        )

    def test_panel_and_joint(self):
        ok = {"greedy": 20, "reference": 19}
        hard = {"greedy": 20, "reference": 20, "lower": 20}
        unknown = {"greedy": 20, "reference": 20}
        results = panel([ok, hard, unknown], 2)
        self.assertEqual(results["pass_count_bounds"], [1, 2])
        self.assertEqual(results["status"], "unresolved")
        self.assertEqual(panel([ok, hard, unknown], 1)["status"], "feasible")
        self.assertEqual(panel([ok, hard, unknown], 3)["status"], "blocked")
        limits = [4, 4]
        outputs = [[3, 5], [5, 3]]
        self.assertTrue(joint(limits, outputs)["all_individually_met"])
        self.assertEqual(joint(limits, outputs)["status"], "unresolved")
        self.assertEqual(joint(limits, outputs, True)["status"], "blocked")
        self.assertEqual(joint(limits, [*outputs, [4, 4]])["witness_indices"], [2])

    def test_reject_bad_evidence(self):
        for fn, args in [
            (check, (True, 2)),
            (check, (5, 4, 6)),
            (check, ([5, 2], 1)),
            (check, (4, 5, 4, 3)),
            (panel, ([],)),
            (joint, ([1], [[True]])),
            (risk, ([0.5],)),
            (risk, ([2],)),
            (finite, (3, 4, 1)),
            (finite, (1, 1, 1, 2)),
            (Rule, ("ft",)),
            (Rule, ("absolute", 0)),
        ]:
            with self.assertRaises((ValueError, TypeError)):
                fn(*args)
        with self.assertRaises(ValueError):
            Rule(error=1)

    def test_portable_cli(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "standalone.pyz"
            other = Path(temp) / "second.pyz"
            build(path)
            build(other)
            self.assertEqual(path.read_bytes(), other.read_bytes())
            with self.assertRaises(FileExistsError):
                build(path)
            with ZipFile(path) as f:
                self.assertIsNone(f.testzip())
                self.assertEqual(len(f.namelist()), 5)
            sample = Path(__file__).with_name("example.json")
            raw = subprocess.check_output(
                [sys.executable, "-I", str(path), "panel", str(sample)], cwd=temp
            )
            self.assertEqual(json.loads(raw)["pass_count_bounds"], [3, 3])

    def test_cli(self):
        cmd = [sys.executable, "-B", "-m", "thresholds", "panel", "--require-feasible"]
        for doc, code in [
            ('{"inputs":[{"greedy":21,"reference":21,"lower":21}]}', 1),
            ('{"inputs":[{"greedy":21,"reference":21}]}', 1),
            ('{"inputs":[{"greedy":21,"reference":0,"reference":2}]}', 2),
            ('{"inputs":[{"greedy":20,"reference":19}],"rule":{"amount":0.05}}', 0),
        ]:
            p = subprocess.run(
                cmd, cwd=ROOT, input=doc, capture_output=True, text=True, check=False
            )
            self.assertEqual(p.returncode, code, p.stderr)
            if not code:
                self.assertEqual(json.loads(p.stdout)["inputs"][0]["max_cost"], 19)


class Risks(unittest.TestCase):
    def test_independent(self):
        for q in product(
            [Fraction(0), Fraction(1, 4), Fraction(3, 4), Fraction(1)], repeat=4
        ):
            for k in range(1, 5):
                expected = sum(
                    prod(p if x else 1 - p for x, p in zip(mask, q, strict=True))
                    for mask in product([0, 1], repeat=4)
                    if sum(mask) > 4 - k
                )
                self.assertEqual(risk(list(q), k)["independent"], expected)

    def test_arbitrary(self):
        # Three binary coordinates. Enumerate all equal-mass mixtures of six worlds.
        worlds = list(product([0, 1], repeat=3))
        for k in (1, 2, 3):
            support = {}
            for rows in combinations_with_replacement(worlds, 6):
                q = tuple(
                    Fraction(sum(column), 6) for column in zip(*rows, strict=True)
                )
                support.setdefault(q, set()).add(
                    Fraction(sum(sum(row) > 3 - k for row in rows), 6)
                )
            for q, vals in support.items():
                lo, hi = risk(list(q), k)["arbitrary_dependence"]
                self.assertLessEqual(lo, min(vals))
                self.assertGreaterEqual(hi, max(vals))
                if all((v * 6).denominator == 1 for v in (lo, hi)):
                    self.assertEqual((lo, hi), (min(vals), max(vals)))

    def test_finite(self):
        for n in range(1, 9):
            for size in range(1, n + 1):
                groups = list(combinations(range(n), size))
                for k, m in product(range(1, size + 1), range(n + 1)):
                    count = sum(sum(x >= m for x in group) < k for group in groups)
                    self.assertEqual(
                        finite(n, m, size, k)["without_replacement"],
                        Fraction(count, len(groups)),
                    )


class Evidence(unittest.TestCase):
    def test_all_uncertain_assignments(self):
        _, data = validate.datasets()
        rows = validate.paired(data)
        fit = validate.panels(data["fit"], "no_worse")[10:]
        compression = validate.panels(data["codec"], "any")[10:]
        groups = [fit, compression]
        idx = [
            (i, j)
            for i, g in enumerate(groups)
            for j, p in enumerate(g)
            if p["status"] == "unresolved"
        ]
        self.assertEqual(len(idx), 5)
        tails = []
        for mask in product([False, True], repeat=len(idx)):
            first, second = [
                [r["status"] == "blocked" for r in group] for group in groups
            ]
            for (i, j), value in zip(idx, mask, strict=True):
                (first, second)[i][j] = value
            a = sum(x and not y for x, y in zip(first, second, strict=True))
            b = sum(y and not x for x, y in zip(first, second, strict=True))
            tails.append(
                7
                * Fraction(
                    sum(comb(a + b, h) for h in range(a, a + b + 1)), 2 ** (a + b)
                )
            )
        self.assertEqual(max(tails), Fraction(2653, 134217728))
        self.assertEqual(max(tails), rows["codec"]["adjusted_p"])
        for name, row in rows.items():
            if name != "codec":
                self.assertEqual(row["adjusted_p"], 7 / 2**26)

    def test_cheap_lower_bound(self):
        samples = [(x, y + x % 2) for x in range(16) for y in (-1, 0, 2)]
        # Replace the cyclic predictions with free integers of the same total.
        # Dynamic programming gives the relaxed answer independently.
        opt = {0: 0}
        for x in range(16):
            next_opt = {}
            for estimate in range(-5, 6):
                loss = sum(abs(y - estimate) for t, y in samples if x == t)
                for old, value in opt.items():
                    n = old + estimate
                    next_opt[n] = min(next_opt.get(n, 10**6), value + loss)
            opt = next_opt
        for total in (-40, -7, 0, 8, 24, 45, 60):
            waves = [[total]]
            self.assertEqual(
                validate.screening(samples, waves), (min(opt.values()), opt[total])
            )

    def test_published_counts(self):
        original, series = validate.datasets()
        self.assertEqual(
            validate.recheck(original["fit"], "no_worse")["status"], "blocked"
        )
        for name, rows in original.items():
            if name != "fit":
                self.assertEqual(validate.recheck(rows, "any")["status"], "feasible")
        for name, rows in series.items():
            result = validate.decisions(validate.panels(rows, "original"))
            self.assertEqual(result["blocked"], {"initial": 37, "fit": 32}.get(name, 0))
            self.assertEqual(result["unresolved"], 3 if name == "codec" else 0)
            pessimistic = validate.decisions(validate.panels(rows, "no_worse"))
            self.assertEqual(
                pessimistic["blocked"], {"initial": 37, "fit": 29}.get(name, 0)
            )

    def test_reproduce(self):
        results = validate.report()
        for key, level in results["controls"]["all"].items():
            self.assertEqual(level["blocked"]["feasible"], 0)
            self.assertEqual(level["feasible"]["blocked"], 0)
            if key == "proof":
                self.assertEqual(
                    level["blocked"]["unresolved"] + level["feasible"]["unresolved"], 0
                )
        path = Path(__file__).with_name("results.json")
        self.assertEqual(
            json.dumps(results, indent=2, sort_keys=True, default=str) + "\n",
            path.read_text(),
        )
