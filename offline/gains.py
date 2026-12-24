"""Count saved grade differences above exploratory cutoffs."""

import json
from statistics import mean

from live.analysis import HERE, ROOT, allocation, read
from live.robustness.report import EPS

POINTS = (0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5)


def tally(values):
    return {
        str(p): sum(x > EPS if p == 0 else x >= p / 100 - EPS for x in values)
        for p in POINTS
    }


def report():
    pairs = allocation(read(HERE / "measures.json"))
    tags = read(ROOT / "external/unconstrained.json")["affected_cases"]
    omitted = set(tags["visible"] + tags["hidden"])
    bank = read(HERE / "robustness/aggregates.json")["cases"]
    out = {}
    for subset, omit in (("all", set()), ("strict", omitted)):
        out[subset] = {}
        for task in ("bpp", "tsp", "both"):
            groups = {}
            for (name, w), pair in pairs.items():
                if name in omit or (task != "both" and not name.startswith(task)):
                    continue
                for arm, row in pair.items():
                    assert row["status"] == "complete" and row["pass"] == arm
                    groups.setdefault(name, []).append(row)
            assert all(len(rows) == 6 for rows in groups.values())
            results = {"cases": len(groups), "attempts": 6 * len(groups)}
            for label in ("starter", "best_per_input"):
                deltas = {}
                room = []
                for name, rows in groups.items():
                    baselines = [
                        row["starter"] if label == "starter" else bank[name][label]
                        for row in rows
                    ]
                    assert len(set(baselines)) == 1 and all(
                        0 < row["final"] <= 1 for row in rows
                    )
                    room.extend(1 - b for b in baselines)
                    deltas[name] = [
                        row["final"] - b for row, b in zip(rows, baselines, strict=True)
                    ]
                results[label] = {
                    "room_up_to_one": tally(room),
                    "attempts": tally([x for vals in deltas.values() for x in vals]),
                    "case_means": tally([mean(vals) for vals in deltas.values()]),
                    "all_six": tally([min(vals) for vals in deltas.values()]),
                }
            out[subset][task] = results
    return out


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
