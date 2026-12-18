"""Copy the starting fit, use zero phases, correlate separately or descend one phase at a time."""
import json
from pathlib import Path

import numpy as np

MEMBERS = ("initial", "unshifted", "correlation", "descent")


def solve(instance, member):
    if member == "initial":
        return instance["initial"]
    y = np.asarray([v for _, v in sorted(instance["samples"])]).reshape(-1, 3)
    waves = np.asarray(instance["waves"])
    shifts = [0] * len(waves)
    residual = y - waves.sum(axis=0)[:, None]
    if member == "correlation":
        for k, wave in enumerate(waves):
            shifts[k] = max(range(len(wave)), key=lambda s: np.roll(wave, s) @ y[:, 1])
    if member == "descent":
        x = np.arange(len(y))
        index = x[None, :] - x[:, None]
        for _ in range(20):
            before = shifts.copy()
            for k, wave in enumerate(waves):
                residual += np.roll(wave, shifts[k])[:, None]
                scores = np.abs(residual - wave[index][:, :, None]).sum(axis=(1, 2))
                if scores.min() < scores[shifts[k]]:
                    shifts[k] = int(scores.argmin())
                residual -= np.roll(wave, shifts[k])[:, None]
            if before == shifts:
                break
    return shifts


def run(member, argv):
    instance = json.loads(Path(argv[0]).read_bytes())
    Path(argv[1]).write_text(json.dumps({"params": solve(instance, member)}))
