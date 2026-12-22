"""Follow-up analysis with observed stopping times and incomplete secondary scores."""
from collections import Counter
import csv
import json
from math import isfinite
from pathlib import Path
from statistics import mean

import analyze

HERE = Path(__file__).resolve().parent


def summary(rows):
    # The registered stopping calculation does not use scores. Replace the
    # secondary mean with the mean over observed grades, leaving missing values out.
    result = analyze.summarize(rows)
    for label, arm in (("banner", 1), ("control", 0)):
        scores = [r["score"] for r in rows if r["offer"] == arm and isfinite(r["score"])]
        result[label].update(graded=len(scores), mean_score=mean(scores) if scores else None)
    return result


def report(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    expected = {(a, t, i) for a in ("sol", "composer") for t in analyze.TASKS for i in range(1, 13)}
    assert len(rows) == 192
    assert {(r["agent"], r["task"], int(r["attempt"])) for r in rows} == expected
    for r in rows:
        r["timeout"] = int(r["timeout"])
        assert r["timeout"] in (0, 1)
        r["score"] = float(r["score"]) if r["score"] else float("nan")
        assert isfinite(r["score"]) == (r["interruption"] == "")
        r["offer"] = int(r["offer"]) if r["offer"] else None
        assert r["offer"] in (None, 0, 1)
        assert bool(r["elapsed"]) == (r["offer"] is not None)
        if r["interruption"] == "quota":
            assert r["offer"] is None and not r["timeout"]
        if r["offer"] is not None:
            elapsed = float(r["elapsed"])
            assert 0 <= elapsed <= float(r["duration"])
            if r["interruption"] == "execution":
                assert elapsed > 180
            r["rapid"] = int(not r["timeout"] and elapsed <= 90)
    assert Counter(r["interruption"] for r in rows) == {"": 184, "execution": 1, "grading": 1, "quota": 6}
    return {a: summary([r for r in rows if a == "pooled" or r["agent"] == a])
            for a in ("pooled", "composer", "sol")}


if __name__ == "__main__":
    print(json.dumps(report(HERE / "measures.csv"), indent=2, allow_nan=False))
