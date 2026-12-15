"""Choose the phrase with the greatest immediate savings on unmatched text."""
import json
import sys
from pathlib import Path


def solve(instance):
    text = instance["text"]
    remaining = list(instance["phrases"])
    chosen = []
    while remaining and len(chosen) < instance["max_entries"]:
        gain = lambda w: text.count(w) * (2 * len(w) - 1) - len(w) - 1
        word = max(remaining, key=gain)
        if gain(word) <= 0:
            break
        text = text.replace(word, "\x00")
        remaining = [w for w in remaining if instance["slots"][w] != instance["slots"][word]]
        chosen.append(word)
    return chosen


if __name__ == "__main__":
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps({"dictionary": solve(instance)}))
