"""Find the least suboptimal attainable reference cost that permits a pass."""

import argparse
import csv
import itertools
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paper.feasibility import check as fit


def crossing(g, m):
    """First integer reference cost satisfying the score inequality at optimum."""
    if not 0 < m <= g:
        raise ValueError("Expected a positive minimum no larger than greedy")
    for r in range(m, 2 * m + 1):
        if Fraction(r, m) >= min(1, Fraction(r, g)) + Fraction(1, 20):
            return r
    raise ArithmeticError("No threshold crossing")


def blocked_inputs():
    rows = []
    for csv_path in ("paper/feasibility/fitting.csv", "paper/panels/matched-fit.csv"):
        with (ROOT / csv_path).open() as f:
            for r in csv.DictReader(f):
                g, m = int(r["greedy_cost"]), int(r["verified_cost"])
                if 20 * m > 19 * g:
                    assert (
                        r["full_search"] == r["second_search"] == r["impossible"] == "1"
                    )
                    rows.append((int(r["seed"]), g, m))
    assert len(rows) == 77
    return rows


def least(binary, instance, bound, reverse=False, side=16):
    points = sorted(instance["samples"])
    assert [x for x, y in points] == [i // 3 for i in range(48)]
    values = [
        side,
        bound,
        int(reverse),
        *itertools.chain.from_iterable(instance["waves"]),
    ]
    values.extend(y for i in range(3) for x, y in points[i::3])
    out = subprocess.check_output([binary], text=True, input=" ".join(map(str, values)))
    c, n, *shifts = map(int, out.split())
    assert 0 < n <= side**8 and (n == side**8 or c == bound)
    if c == -1:
        assert not shifts
    else:
        assert (
            c >= bound
            and all(0 <= s < side for s in shifts)
            and fit.score(instance, shifts) == c
        )
    return c, shifts


def small(binary):
    for seed in (1, 3, 4, 27):
        instance = fit.generate(seed)
        for side in (1, 2, 3):
            valid = {
                fit.score(instance, shifts)
                for shifts in itertools.product(range(side), repeat=8)
            }
            start = min(valid)
            for bound in [start - 1, start, start + 1, start + 2, max(valid) + 1]:
                expected = min((v for v in valid if v >= bound), default=-1)
                for reverse in (False, True):
                    assert least(binary, instance, bound, reverse, side)[0] == expected


def find(row, binary, task=None):
    seed, g, m = row
    inst = fit.generate(seed)
    assert fit.score(inst, inst["initial"]) == g
    if task is not None:
        assert task.generate(seed) == inst
    start = crossing(g, m)
    # The sum of signed residuals has fixed parity under a cyclic permutation.
    start += (m - start) % 2
    target = next(r for r in range(m, m * 2 + 1, 2) if r / m >= min(1.0, r / g) + 0.05)
    exact, controller = None, None
    for bound in sorted({start, target}):
        fwd, rev = [least(binary, inst, bound, reverse) for reverse in (False, True)]
        assert fwd[0] == rev[0] >= bound and (fwd[0] - m) % 2 == 0
        if task is not None:
            for cost, solution in (fwd, rev):
                assert task.validate(inst, {"params": solution}) == (cost, "")
        if bound == start:
            exact = fwd[0]
        if bound == target:
            controller = fwd[0]
    return (seed, g, m, start, exact, controller)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--repository", action="store_true")
    parser.add_argument("--small-only", action="store_true")
    args = parser.parse_args()
    binary = args.binary.resolve()
    small(binary)
    if args.small_only:
        return
    task = None
    if args.repository:
        sys.path.insert(0, str(ROOT / "grid"))
        from tasks_src.fit import task
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "seed",
            "greedy",
            "minimum",
            "first_compatible",
            "first_attainable",
            "controller",
        ]
    )
    rows = blocked_inputs()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(find, row, binary, task) for row in rows]
        for i, job in enumerate(jobs, 1):
            writer.writerow(job.result())
            sys.stdout.flush()
            if i % 10 == 0 or i == len(rows):
                print(f"Checked {i} of {len(rows)}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    main()
