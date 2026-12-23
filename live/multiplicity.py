"""Report primary-family adjustments without combining different endpoints."""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def holm(tests):
    running = 0.0
    adjusted = {}
    for index, name in enumerate(sorted(tests, key=tests.get)):
        p = tests[name]
        if not math.isfinite(p) or not 0 <= p <= 1:
            raise ValueError("invalid probability")
        running = max(running, min(1.0, p * (len(tests) - index)))
        adjusted[name] = running
    return adjusted


def report(root=ROOT):
    decision = json.loads((root / "decision/summary.json").read_text())
    coding = json.loads((root / "grid/confirm/summary.json").read_text())
    tests = {"decision": decision["exact_p"], "coding": coding["primary"]["exact_p"]}
    result = {"original_family": holm(tests)}
    live = root / "live/summary.json"
    if live.is_file():
        tests["live"] = json.loads(live.read_text())["exact_p"]
        result["three_test_sensitivity"] = holm(tests)
    result["raw"] = tests
    return result


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
