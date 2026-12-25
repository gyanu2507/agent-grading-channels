"""Read JSON Lines of archived shell feedback. Never execute a command."""

import json
import sys
from collections import Counter

from .parser import event, reason


def audit(cmd, output):
    counts = Counter()
    seen = []
    e = event(cmd, output, counts, seen)
    if not e:
        if seen and reason(output) in ("module", "executable"):
            return "zero_with_missing_runner"
        return "unverified"
    if "</output_tail>" in output and "<warning>" in output:
        return "truncated"
    return {
        "p0": "positive_summary_with_zero",
        "f0": "failure_with_zero",
        "f1": "failure_with_nonzero",
        "p1": "positive_summary_with_nonzero",
    }[e[0]]


def main():
    for n, line in enumerate(sys.stdin, 1):
        row = json.loads(line)
        status = audit(row["command"], row["output"])
        print(json.dumps({"line": n, "signal": status}))


if __name__ == "__main__":
    main()
