"""Regenerate and verify every live task in a new directory, without a model."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from live.analysis import allocation
from live.build import HERE, allocate, cases, dump, read, sha


def original_assignment(rows):
    groups = allocation(rows)
    return {
        f"{wave}/{case}": next(arm for arm, row in pair.items() if row["slot"] == 0)
        for (case, wave), pair in groups.items()
    }


def rebuild(source, target):
    target.mkdir(parents=True, exist_ok=False)
    (target / "logs").mkdir()
    expected = read(HERE / "freeze.json")
    dump(target / "assignment.json", original_assignment(read(HERE / "measures.json")))
    assert sha(target / "assignment.json") == expected["assignment.json"]
    cases(source, target / "cases")
    allocate(target)
    assert sha(target / "manifest.json") == expected["manifest.json"]
    print("Both pre-collection digests matched. Rebuilt 192 tasks.")


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("new_directory", type=Path)
    args = parser.parse_args()
    rebuild(args.cache, args.new_directory)
