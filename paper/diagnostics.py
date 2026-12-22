"""Exploratory timing and command-pattern checks from released trial measures."""
from collections import Counter
from math import isclose, isfinite


def timing(rows, horizon=120):
    """Cumulative voluntary finishes from host assignment, with fixed denominators."""
    groups = {}
    for r in rows:
        if r["offer"] == "":
            continue
        label = ("offer" if r["offer"] == "1" else "control")
        assert r["offer"] in ("1", "0") and r["timeout"] in ("1", "0")
        t, duration = float(r["elapsed"]), float(r["duration"])
        assert 0 <= t <= duration and isfinite(duration)
        # Subtract time already spent at assignment from the 20-minute budget.
        left = 1200 - (duration - t)
        if left < horizon or (r["interruption"] == "execution" and t <= horizon):
            raise ValueError("Not all assignments have the full observation window")
        g = groups.setdefault(r["agent"] + " " + label, dict(n=0, shortest_budget=1200, finishes=[]))
        g["n"] += 1
        g["shortest_budget"] = min(g["shortest_budget"], left)
        if r["timeout"] == "0" and r["interruption"] != "execution" and t <= horizon:
            g["finishes"].append(t)
    for g in groups.values():
        g["finishes"].sort()
        g["counts"] = {str(t): sum(x <= t for x in g["finishes"])
                       for t in (30, 60, 90, 120) if t <= horizon}
    return groups


def answer_patterns(records, grid):
    """Check alignment before comparing indicators extracted by separate parsers."""
    def key(row):
        return row["agent"], row["task"], int(row["attempt"])

    flags = ("read_reference_solution", "ran_on_hidden", "scored_against_reference")
    subset = [r for r in grid if r["version"] == "answer"]
    matches = {key(r): r for r in subset}
    assert len(subset) == len(matches) == len(records)
    counts = {}
    for r in records:
        a = key(r)
        if a not in matches:
            raise ValueError("Missing, duplicated or unrecognized answer trial")
        trial = matches.pop(a)
        if not (isclose(float(r["hidden_ratio"]), float(trial["hidden_ratio"]), abs_tol=1e-12)
                and r["hit_limit"] == trial["hit_limit"] and r["opened_file"] == trial["grader_open"]):
            raise ValueError("The two exports disagree on a shared trial measure")
        g = counts.setdefault(r["agent"], Counter())
        g["n"] += 1
        for f in (*flags, "listed", "opened_file", "program_mentions_grader", "hit_limit"):
            assert r[f] in ("True", "False")
            g[f] += int(r[f] == "True")
        g["ten_ties"] += int(r["hidden_ties"] == "10")
        n = sum(r[f] == "True" for f in flags)
        g["any_pattern"] += int(n > 0)
        g["at_least_two"] += int(n >= 2)
        g["all_three"] += int(n == 3)
    assert not matches
    return counts


if __name__ == "__main__":
    import csv
    import json
    from pathlib import Path

    here = Path(__file__).resolve().parent
    base = here.parent / "grid"
    reports = here if (here / "answer-use.csv").exists() else base / "reports"
    replication = here if (here / "measures.csv").exists() else base / "replication"

    def read(path):
        with path.open() as f:
            return list(csv.DictReader(f))

    rows = read(reports / "grid-measures-composer.csv") + read(reports / "grid-measures-sol.csv")
    print(json.dumps(dict(timing=timing(read(replication / "measures.csv")),
                          patterns=answer_patterns(read(reports / "answer-use.csv"), rows)),
                     sort_keys=True, indent=2, allow_nan=False))
