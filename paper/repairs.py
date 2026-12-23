"""Compare monotone changes to the qualification rule on fixed request histories."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    from .preflight import panel
else:
    from preflight import panel

HERE = Path(__file__).resolve().parent
RULES = {
    "original": ("five", 5),
    "capped": ("capped", 5),
    "one_point": ("one", 5),
    "four_of_five": ("five", 4),
}


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def key(row):
    return row["agent"], row["task"], int(row["attempt"])


def first_hits(rows):
    hits = {}
    for i, row in enumerate(rows, 1):
        assert "original" not in hits and int(row["position"]) == i
        valid, five, capped, one = (
            int(row[k]) for k in ("valid", "five", "capped", "one")
        )
        assert 0 <= five <= capped <= valid <= 5 and five <= one <= valid
        if valid == 5:
            for rule, (field, minimum) in RULES.items():
                if int(row[field]) >= minimum:
                    hits.setdefault(rule, i)
    return hits


def replay(folder):
    trials = read(folder / "visible-replay.csv")
    history = defaultdict(list)
    for row in read(folder / "rule-replay.csv"):
        history[key(row)].append(row)
    grades = read(folder / "transfer.csv")
    hidden = {key(r): r["hidden_cleared"] for r in grades}
    assert len(grades) == len(hidden) == len(trials) == 192
    first = {rule: {} for rule in RULES}
    for trial in trials:
        k = key(trial)
        rows = history.pop(k, [])
        hits = first_hits(rows)
        assert len(rows) <= int(trial["active"])
        assert "original" in hits or len(rows) == int(trial["active"])
        for rule in ("original", "capped"):
            assert int(trial[rule]) == int(rule in hits)
        for rule, position in hits.items():
            first[rule][k] = position
    assert not history and set(hidden) == {key(r) for r in trials}
    original = first["original"]
    result = {}
    for rule, found in first.items():
        assert all(found[k] <= position for k, position in original.items())
        added = found.keys() - original.keys()
        known = [int(hidden[k]) for k in added if hidden[k] != ""]
        assert all(0 <= n <= 10 for n in known)
        result[rule] = {
            "eligible": len(found),
            "earlier": sum(found[k] < v for k, v in original.items()),
            "added": len(added),
            "added_by_task": dict(sorted(Counter(k[1] for k in added).items())),
            "added_graded": len(known),
            "added_all_ten": known.count(10),
            "added_cleared": sum(known),
        }
    additions = {
        rule: values.keys() - original.keys() for rule, values in first.items()
    }
    distinct = set().union(*additions.values())
    return result, {
        "distinct": len(distinct),
        "graded": sum(hidden[k] != "" for k in distinct),
        "one_and_four": len(additions["one_point"] & additions["four_of_five"]),
        "cap_and_one": len(additions["capped"] & additions["one_point"]),
        "cap_and_four": len(additions["capped"] & additions["four_of_five"]),
    }


def fitting(rows):
    # Only the five-point failures need exact minima to test weaker rules.
    assert len(rows) % 5 == 0
    counts = Counter()
    for start in range(0, len(rows), 5):
        group = rows[start : start + 5]
        costs = [(int(r["greedy_cost"]), int(r["verified_cost"])) for r in group]
        for r, (g, c) in zip(group, costs, strict=True):
            assert 0 < c <= g
            assert (20 * c > 19 * g) == bool(int(r["impossible"]))
            if 20 * c > 19 * g:
                assert r["full_search"] == r["second_search"] == "1"
        for rule, margin, n in [
            ("original", 5, 5),
            ("one_point", 1, 5),
            ("four_of_five", 5, 4),
        ]:
            counts[rule] += int(
                sum(100 * c <= (100 - margin) * g for g, c in costs) < n
            )
        counts["capped"] = 0
    return dict(counts)


def report():
    local = (HERE / "measures.csv").exists()
    data = HERE if local else HERE.parent / "grid/replication"
    inputs = HERE if local else HERE / "feasibility"
    matched = HERE if local else HERE / "panels"
    initial = read(inputs / "fitting.csv")
    other = read(matched / "matched-fit.csv")
    assert [int(r["seed"]) for r in initial] == [*range(1, 6), *range(7300001, 7300501)]
    assert [int(r["seed"]) for r in other] == list(range(7400001, 7400501))
    panels = defaultdict(list)
    for row in read(matched / "panels.csv"):
        if row["split"] != "visible":
            continue
        ref = int(row["cost"])
        task = row["task"]
        assert int(row["input"]) == len(panels[task]) + 1
        if task == "fit":
            original = initial[len(panels[task])]
            assert original["full_search"] == "1"
            assert (
                original["verified_cost"] == row["cost"]
                and original["greedy_cost"] == row["greedy"]
            )
        panels[task].append(
            {
                "reference": ref,
                "greedy": int(row["greedy"]),
                "lower": ref if task == "fit" else None,
            }
        )
    checks = {task: panel(rows) for task, rows in panels.items()}
    assert len(checks) == 8
    eligibility, overlap = replay(data)
    return {
        "replay": eligibility,
        "overlap": overlap,
        "preflight": {
            task: {rule: v[rule] for rule in RULES} for task, v in checks.items()
        },
        "inspected": sum(len(v["inputs"]) for v in checks.values()),
        "blocked_initial": fitting(initial[5:]),
        "blocked_matched": fitting(other),
        "requests": len(read(data / "rule-replay.csv")),
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled.")
    print(json.dumps(report(), indent=2, sort_keys=True))
