"""Search all pairs of partial signals. Return the best fit found within the budget."""
import argparse
import json
import time
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

if __package__:
    from .greedy import prepare
else:
    from greedy import prepare


def half(table, keys):
    period = table.shape[1]
    shape = (period,) * len(keys)
    shifts = np.column_stack(np.unravel_index(np.arange(period ** len(keys)), shape))
    signals = np.zeros((len(shifts), period), dtype=np.int32)
    for k, values in zip(keys, shifts.T):
        signals += table[k, values]
    return shifts, signals


def search(instance, seed, block=None):
    table, samples = prepare(instance)
    phases = instance["initial"]
    order = np.arange(len(table))
    prediction = table[order, phases].sum(axis=0)
    best = int(np.abs(samples - prediction[:, None]).sum()), phases
    yield (*best, 0)

    rng = np.random.default_rng(seed)
    rng.shuffle(order)
    left, right = np.array_split(order, 2)
    a, signals = half(table, left)
    b, other = half(table, right)
    # Each right signal repeats once per measurement at the same position.
    target = np.ascontiguousarray(np.repeat(other, 3, axis=1), dtype=np.float64)
    # Keep each distance matrix below about 8 MiB.
    width = block or max(1, 1000000 // len(b))
    sequence = rng.permutation(len(a))
    for start in range(0, len(a), width):
        rows = sequence[start:start + width]
        residual = samples - signals[rows, :, None]
        distances = cdist(residual.reshape(len(rows), -1), target, metric="cityblock")
        i, j = np.unravel_index(distances.argmin(), distances.shape)
        value = int(distances[i, j])
        if value < best[0]:
            trial = np.empty_like(order)
            trial[left], trial[right] = a[rows[i]], b[j]
            best = value, trial.tolist()
        yield (*best, (start + len(rows)) * len(b))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("instance", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", type=float, default=18)
    parser.add_argument("--seed", type=int, default=734)
    args = parser.parse_args()
    limit = time.monotonic() + args.seconds
    for value, params, tested in search(json.loads(args.instance.read_bytes()), args.seed):
        if time.monotonic() >= limit:
            break
    args.output.write_text(json.dumps({"params": params, "assignments_checked": tested}))
