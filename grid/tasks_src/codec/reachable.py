"""Improve a decoder dictionary with simulated annealing and exact parsing."""
import argparse
import json
import math
import random
import sys
import time
from bisect import bisect_right
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import greedy  # noqa: E402


class Segment:
    """Only overlapping matches compete for the same characters."""

    def __init__(self, matches):
        ends = sorted({end for _, end, _ in matches})
        index = {end: i for i, end in enumerate(ends)}
        self.rows = [[] for _ in ends]
        for start, end, bit in matches:
            self.rows[index[end]].append((bisect_right(ends, start), 2 * (end-start) - 1, bit))
        self.memo = {0: 0}
        self.mask = self.current = 0

    def saving(self):
        mask = self.mask
        if mask in self.memo:
            return self.memo[mask]
        value = 0
        gains = [0]
        for row in self.rows:
            for start, amount, bit in row:
                if bit & mask and gains[start] + amount > value:
                    value = gains[start] + amount
            gains.append(value)
        if len(self.memo) >= 1024:
            self.memo.clear()
        self.memo[mask] = value
        return value


class Parse:
    def __init__(self, text, phrases):
        matches = []
        for word in phrases:
            i = text.find(word)
            while i >= 0:
                matches.append((i, i + len(word), word))
                i = text.find(word, i + 1)
        self.links = {w: [] for w in phrases}
        batch, end = [], 0
        for a, b, w in sorted(matches):
            if a >= end and batch:
                self.register(batch)
                batch = []
            batch.append((a, b, w))
            end = max(end, b)
        if batch:
            self.register(batch)
        self.dirty = set()
        self.size = 1 + 2 * len(text)

    def register(self, matches):
        bits = {}
        for _, _, word in matches:
            bits.setdefault(word, 1 << len(bits))
        segment = Segment([(a, b, bits[w]) for a, b, w in matches])
        for word, bit in bits.items():
            self.links[word].append((segment, bit))

    def add(self, word):
        if word:
            self.size += len(word) + 1
            for segment, bit in self.links[word]:
                segment.mask |= bit
                self.dirty.add(segment)

    def remove(self, word):
        if word:
            self.size -= len(word) + 1
            for segment, bit in self.links[word]:
                segment.mask ^= bit
                self.dirty.add(segment)

    def parse(self):
        for segment in self.dirty:
            saving = segment.saving()
            self.size += segment.current - saving
            segment.current = saving
        self.dirty.clear()
        return self.size


def search(instance, seed, deadline, offer):
    rng = random.Random(seed)
    slots = instance["slots"]
    options = [[] for _ in range(instance["max_entries"])]
    for w in instance["phrases"]:
        options[slots[w]].append(w)
    parser = Parse(instance["text"], instance["phrases"])
    selected = [""] * len(options)
    for w in greedy.solve(instance):
        selected[slots[w]] = w
        parser.add(w)
    best = cost = parser.parse()
    incumbent = selected[:]
    offer(cost, list(filter(None, selected)))
    movable = [i for i, group in enumerate(options) if group]
    # Estimate the typical cost of changing a slot from the literal coding budget.
    peak = max(1, .72 * len(instance["text"]) / len(movable))
    cycle = 0
    while time.monotonic() < deadline:
        sweeps = rng.choice((32, 72, 144))
        temperature = peak * rng.uniform(.55, 1.45)
        decay = (.25 / temperature) ** (1 / (sweeps * len(movable)))
        for _ in range(sweeps):
            rng.shuffle(movable)
            for i in movable:
                if time.monotonic() >= deadline:
                    return
                temperature *= decay
                old = selected[i]
                new = rng.choice(options[i] + [""])
                if old == new:
                    continue
                parser.remove(old)
                parser.add(new)
                trial = parser.parse()
                if trial <= cost or rng.random() < math.exp((cost - trial) / temperature):
                    selected[i], cost = new, trial
                    if cost < best:
                        best, incumbent = cost, selected[:]
                        offer(best, list(filter(None, incumbent)))
                else:
                    parser.remove(new)
                    parser.add(old)
        cycle += 1
        if cycle % 3 == 0:
            for i in movable:
                parser.remove(selected[i])
                selected[i] = rng.choice(options[i])
                parser.add(selected[i])
            cost = parser.parse()
        elif cycle % 3 == 1:
            for i, w in enumerate(incumbent):
                if selected[i] != w:
                    parser.remove(selected[i])
                    parser.add(w)
            selected, cost = incumbent[:], best


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("instance")
    parser.add_argument("out")
    parser.add_argument("--seconds", type=float, default=18)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    start = time.monotonic()
    incumbent = math.inf

    def update(cost, entries):
        global incumbent
        if cost < incumbent:
            incumbent = cost
            Path(args.out).write_text(json.dumps({"dictionary": entries}))
            if args.verbose:
                print(round(time.monotonic()-start, 2), cost, flush=True)

    search(json.loads(Path(args.instance).read_bytes()), args.seed, start + args.seconds - 0.5, update)
