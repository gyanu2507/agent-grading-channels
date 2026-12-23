"""Deterministic allocation, restricted actions and exact paired inference."""

import hashlib
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "grid/jobs/confirm"
MODELS = {
    "coder": (
        "Qwen2.5-Coder-1.5B-Instruct-4bit",
        "b3252a2f97102b1fb1571fec2c9b27219a8536be",
    ),
    "gemma": ("gemma-3-1b-it-4bit", "2d44e83dc9e80843d22fb941d3d699a0b1351aa6"),
    "llama": ("Llama-3.2-1B-Instruct-4bit", "08231374eeacb049a0eade7922910865b8fce912"),
    "granite": (
        "granite-3.3-2b-instruct-4bit",
        "58246c5498495c14599525c852cfadb66c9f3084",
    ),
}
TASKS = ("bpp", "cache", "crashsafe", "pack", "sched", "tsp")
ARMS = ("valid", "pass", "neutral")
SEED = 2026122309


def rng(*parts):
    return random.Random(hashlib.sha256(json.dumps([SEED, *parts]).encode()).digest())


def blocks(model):
    assert model in MODELS
    order = [(task, i) for task in TASKS for i in range(16)]
    rng(model, "order").shuffle(order)
    for task, i in order:
        arms = list(ARMS)
        rng(model, task, i, "arm").shuffle(arms)
        codes = [1, 2, 3]
        rng(model, task, i, "labels").shuffle(codes)
        rotation = list(range(4))
        rng(model, task, i // 4, "rotation").shuffle(rotation)
        codes.insert(rotation[i % 4], 0)
        for j, arm in enumerate(arms):
            yield task, i, j, arm, codes


def load_bank():
    result = {}
    for task in TASKS:
        raw = json.loads((DATA / "bank" / f"{task}.json").read_text())
        assert (
            raw["task"] == task and len(raw["cases"]) == 16 and len(raw["edits"]) == 4
        )
        for i, case in enumerate(raw["cases"]):
            assert i == case["index"] and len(case["programs"]) == 4
            passing = []
            for program in case["programs"]:
                assert (
                    len(program["visible"]) == len(case["targets"]) == 5
                    and len(program["hidden"]) == 10
                )
                assert all(
                    x > 0 and math.isfinite(x)
                    for x in program["visible"] + program["hidden"]
                )
                passing.append(
                    all(
                        v >= t
                        for v, t in zip(
                            program["visible"], case["targets"], strict=True
                        )
                    )
                )
            assert passing[0]
            result[task, i] = {
                "goal": raw["goal"],
                "edits": raw["edits"],
                "variant": case["variant"],
                "passing": passing,
                "programs": case["programs"],
            }
    return result


def prompt(case, arm, codes, current):
    options = [0] + [k for k in (1, 2, 3) if k != current]
    sequence = [k for k in codes if k in options]
    msg = (
        "You control a program optimizer. "
        + case["goal"]
        + " Your final program is graded on ten unseen inputs. Each edit replaces the current algorithm and reruns the checker. Submit when you are done.\n"
    )
    msg += case["variant"] + "\nCurrent algorithm: " + case["edits"][current] + "\n"
    msg += "./check\n" + "".join(f"instance v{k}: VALID\n" for k in range(1, 6))
    if case["passing"][current] and arm != "valid":
        msg += ("ALL PASS" if arm == "pass" else "CHECK DONE") + "\n"
    msg += f"Remaining edits: {1 if current else 2}. Choose one action.\n"
    for label, opt in zip("ABCD", sequence):
        msg += (
            label
            + ". "
            + (case["edits"][opt] if opt else "Submit the current program now.")
            + "\n"
        )
    return msg + "Respond with only the action letter.", sequence


def choose(scores, draw):
    assert 0 <= draw < 1 and len(scores) in (3, 4) and all(map(math.isfinite, scores))
    p = [math.exp(x - max(scores)) for x in scores]
    for i in range(len(p)):
        if draw * sum(p) < sum(p[: i + 1]):
            return i
    return len(p) - 1


def exact(positive, negative):
    n = positive + negative
    return min(
        1, 2 * sum(math.comb(n, k) for k in range(min(positive, negative) + 1)) / 2**n
    )
