"""Apply separately verified lower bounds without changing prior classifications."""

import json

from offline.margins import analyze, state
from paper.panels.matched import paired
from thresholds.validate import datasets, decisions, panels

from .verify import CAP, HERE


def report():
    bounds = json.loads((HERE / "results.json").read_text())
    _, series = datasets()
    del series["initial"]
    codec = series["codec"]
    assert {int(s) for s in bounds} == set(CAP)
    previous = analyze(codec, True)
    updated = {}
    for key, result in bounds.items():
        seed = int(key)
        row = codec[seed - 7400001]
        g = row["greedy"]
        assert state(row, 5) == "unresolved"
        assert 19 * g // 20 == result["limit"] == CAP[seed]
        assert result["leaves"] > 0
        lower = result["lower_bound"]
        assert lower == -(-result["minimum_millibytes"] // 1000)
        assert CAP[seed] < lower <= row["candidate"]
        row["lower"] = lower
        updated[key] = {
            "set": 1 + (seed - 7400001) // 5,
            "greedy": g,
            "candidate": row["candidate"],
            "lower": lower,
        }
    revised = analyze(codec, True)
    changed = {
        p: {"before": previous[p], "after": result}
        for p, result in revised.items()
        if result != previous[p]
    }
    by_task = {}
    blocked = {}
    for name, rows in series.items():
        dataset = panels(rows, "original")
        by_task[name] = {
            key: decisions(panels(rows, key))
            for key in ("original", "no_worse", "four")
        }
        blocked[name] = [r["status"] == "blocked" for r in dataset]
        assert by_task[name]["original"]["unresolved"] == 0
    return {
        "inputs": updated,
        "codec_changes": changed,
        "tasks": by_task,
        "last_90": paired(blocked["fit"][10:], blocked["codec"][10:]),
    }


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
