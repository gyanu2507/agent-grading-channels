"""Verify public prompt construction and optionally repeat model inference offline."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from decision.collect import engine, episode
from decision.design import HERE, MODELS, blocks


def recheck(model):
    bank = json.loads((HERE / "cases.json").read_text())
    rows = [json.loads(s) for s in (HERE / "actions.jsonl").read_text().splitlines()]
    subset = [row for row in rows if row["model"] == model]
    call = engine(model)
    different = 0
    changed = 0
    largest = 0
    for row, b in zip(subset, blocks(model), strict=True):
        case = bank[f"{b[0]}/{b[1]}"]
        replicate = episode(model, case, b, call)
        if row != replicate:
            different += 1
        if [t["action"] for t in replicate["turns"]] != [
            t["action"] for t in row["turns"]
        ]:
            changed += 1
        for left, right in zip(row["turns"], replicate["turns"], strict=False):
            if left["prompt"] != right["prompt"]:
                continue
            assert all(left[k] == right[k] for k in ("ids", "draw", "chat", "tokens"))
            largest = max(
                largest,
                max(
                    abs(x - y)
                    for x, y in zip(left["logits"], right["logits"], strict=True)
                ),
            )
    return {
        "model": model,
        "episodes": len(subset),
        "different_records": different,
        "different_actions": changed,
        "max_logit_gap_on_matching_prompts": largest,
    }


if __name__ == "__main__":
    assert __debug__
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("model", choices=MODELS)
    print(json.dumps(recheck(cli.parse_args().model)))
