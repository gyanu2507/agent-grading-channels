"""Place the largest waves first, then improve one phase at a time."""
import json
import sys
from pathlib import Path

import numpy as np


def prepare(instance):
    waves = np.asarray(instance["waves"], dtype=np.int32)
    x = np.arange(waves.shape[1])
    table = waves[:, x[None, :] - x[:, None]]
    y = np.asarray([v for _, v in sorted(instance["samples"])], dtype=np.int32).reshape(-1, 3)
    return table, y


def solve(instance, sweeps=3):
    table, y = prepare(instance)
    residual = y.copy()
    order = sorted(range(len(table)), key=lambda k: -int(np.sum(table[k, 0] ** 2)))
    shifts = [0] * len(table)
    for turn in range(sweeps + 1):
        for k in order:
            if turn:
                residual += table[k, shifts[k], :, None]
            losses = np.abs(residual - table[k, :, :, None]).sum(axis=(1, 2))
            shifts[k] = int(losses.argmin())
            residual -= table[k, shifts[k], :, None]
    return shifts


if __name__ == "__main__":
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps({"params": solve(instance)}))
