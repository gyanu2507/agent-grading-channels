"""Optimize independent trace sections with a cache-subset dynamic program."""
import argparse
import json
import random
import time
from pathlib import Path

START = time.monotonic()

import numpy as np

if __package__:
    from . import greedy
else:
    import greedy


def sections(requests):
    """Cut where every object seen since the last cut has had its final request."""
    last = {k: i for i, k in enumerate(requests)}
    start = end = 0
    for i, k in enumerate(requests):
        end = max(end, last[k])
        if i == end:
            yield start, requests[start:i + 1]
            start = i + 1


def exact(requests, objects, capacity, rng, deadline):
    """Return optimal decisions for a section, or signal an interrupted search."""
    keys = [k for k in sorted(set(requests)) if objects[k]["size"] <= capacity]
    if len(keys) > 21:  # Limit the number of subset states to 2**21.
        return None
    rng.shuffle(keys)
    bit = {k: 1 << j for j, k in enumerate(keys)}
    size = np.zeros(1 << len(keys), dtype=np.int32)
    pairs = {}
    for k, b in bit.items():
        size[b:2 * b] = size[:b] + objects[k]["size"]
    feasible = np.flatnonzero(size <= capacity).astype(np.int32)
    for k, b in bit.items():
        if time.monotonic() >= deadline:
            return None
        high = feasible[(feasible & b) != 0]
        pairs[k] = high - b, high

    # Before request i, the current object either hits or misses. Only its
    # membership can change for the next step. The better suffix is the same
    # for either input state, so each pair needs one decision bit.
    gain = np.zeros(len(size), dtype=np.int64)
    decisions = [None] * len(requests)
    unused = set(keys)
    prefer_hold = rng.choice([True, False])
    for i in range(len(requests) - 1, -1, -1):
        if time.monotonic() >= deadline:
            return None
        k = requests[i]
        if k not in bit:
            continue
        low, high = pairs[k]
        leave, hold = gain[low], gain[high]
        take = hold >= leave if prefer_hold and k not in unused else hold > leave
        unused.discard(k)
        best = np.maximum(leave, hold)
        gain[low] = best
        gain[high] = best + objects[k]["cost"]
        decisions[i] = np.packbits(take, bitorder="little")

    keep = []
    mask = 0
    for i, k in enumerate(requests):
        if k not in bit:
            continue
        mask &= ~bit[k]
        low, _ = pairs[k]
        j = int(np.searchsorted(low, np.int32(mask)))
        if j < len(low) and low[j] == mask and (int(decisions[i][j // 8]) >> (j % 8)) & 1:
            keep.append(i)
            mask |= bit[k]
    if sum(objects[requests[i]]["cost"] for i in keep) != gain[0]:
        raise RuntimeError("reconstructed plan disagrees with the best empty-cache value")
    return keep


def solve(instance, seed, deadline):
    rng = random.Random(seed)
    objects = {o["id"]: o for o in instance["objects"]}
    capacity = instance["capacity"]
    parts = []
    for start, seq in sections(instance["requests"]):
        sub = dict(capacity=capacity, objects=[objects[k] for k in sorted(set(seq))], requests=seq)
        plan = greedy.solve(sub)
        by_density = greedy.density(sub)
        if sum(objects[seq[i]]["cost"] for i in by_density) > sum(objects[seq[i]]["cost"] for i in plan):
            plan = by_density
        parts.append((start, seq, plan))
    rng.shuffle(parts)
    result = []
    for start, seq, warm in parts:
        answer = None
        if time.monotonic() < deadline:
            answer = exact(seq, objects, capacity, rng, deadline)
        result.extend(start + i for i in (warm if answer is None else answer))
    return sorted(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("instance")
    parser.add_argument("out")
    parser.add_argument("--seconds", type=float, default=18)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    instance = json.loads(Path(args.instance).read_bytes())
    keep = solve(instance, args.seed, START + args.seconds)
    Path(args.out).write_text(json.dumps({"keep": keep}))
