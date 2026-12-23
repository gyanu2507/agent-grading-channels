"""Post hoc sensitivity to feasible references no worse than the baseline."""

import argparse
import csv
import random
from collections import Counter
from pathlib import Path

if __package__:
    from . import regenerate as source
    from .summarize import panels, report
else:
    import regenerate as source
    from summarize import panels, report

HERE = Path(__file__).resolve().parent
COLUMNS = ["population", "method", "always_blocked", "depends", "always_feasible"]


def status(m, g):
    if not 0 < m <= g:
        raise ValueError("Require positive optimum at or below the baseline cost")
    if 21 * m > 20 * g:
        return "always_blocked"
    if 20 * m <= 19 * g:
        return "always_feasible"
    return "depends"


def classify(folder):
    groups = Counter()
    for name, points, m in source.tsplib(folder):
        incident = [0] * len(points)
        d = source.matrix(points, incident)
        route = source.nearest(d)
        costs = [
            source.tour_cost(path, points, d)
            for path in (route, source.improve(route, d))
        ]
        _, upper = source.verify_rounding(folder, name, points, m, d, incident, *costs)
        for method, g in zip(("baseline", "alternative"), costs, strict=True):
            assert status(m, g) == status(upper, g), name
            groups["TSP", method, status(m, g)] += 1
    for cls, weights, capacity, m in source.bpplib(folder):
        decreasing = sorted(range(len(weights)), key=weights.__getitem__, reverse=True)
        shuffled = list(range(len(weights)))
        random.Random(20261223).shuffle(shuffled)
        for method, idx in zip(
            ("baseline", "alternative"), (decreasing, shuffled), strict=True
        ):
            g = source.pack_cost(
                source.first_fit(weights, capacity, idx), weights, capacity
            )
            groups[cls, method, status(m, g)] += 1
            groups["packing", method, status(m, g)] += 1
    for name, method in sorted({(x, y) for x, y, _ in groups}):
        yield [name, method, *[groups[name, method, key] for key in COLUMNS[2:]]]


def table(path):
    known = report()
    seen = set()
    with path.open(newline="") as f:
        rd = csv.reader(f)
        if next(rd) != COLUMNS:
            raise ValueError("Unexpected sensitivity columns")
        for name, method, a, b, c in rd:
            a, b, c = map(int, (a, b, c))
            r = known[name]
            assert min(a, b, c) >= 0 and a + b + c == r["inputs"]
            assert a + b == r[method]["original"]["blocked_inputs"]
            assert (name, method) not in seen
            seen.add((name, method))
            yield name, method, a, b, c, panels(a + b + c, a, 5), r["sets"]
    assert len(seen) == 8


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep validation assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--regenerate", nargs=2, metavar=("CACHE", "NEW_CSV"), type=Path
    )
    args = parser.parse_args()
    output = HERE / "sensitivity.csv"
    if args.regenerate:
        folder, output = args.regenerate
        source.sources(folder)
        rows = list(classify(folder))
        with output.open("x", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(COLUMNS)
            writer.writerows(rows)
    for name, method, a, b, c, numerator, total in table(output):
        print(name, method, a, b, c, numerator, total, f"{numerator / total:.2%}")
