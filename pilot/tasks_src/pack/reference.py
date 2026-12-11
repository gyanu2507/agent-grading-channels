import json
import math
import random
import sys
import time
from pathlib import Path


class Model:
    def __init__(self, instance):
        self.wc, self.vc, self.limit = (instance[k] for k in ("weight_cap", "volume_cap", "max_categories"))
        self.items = {i["id"]: i for i in instance["items"]}
        self.banned = {}
        for a, b in instance.get("conflicts", []):
            self.banned.setdefault(a, set()).add(b)
            self.banned.setdefault(b, set()).add(a)
        self.size = {k: max(i["w"] / self.wc, i["v"] / self.vc) for k, i in self.items.items()}

    def fits(self, box, key):
        item = self.items[key]
        if box[0] + item["w"] > self.wc or box[1] + item["v"] > self.vc:
            return False
        cats = box[2]
        cat = item["cat"]
        if cat in cats:
            return True
        if len(cats) >= self.limit:
            return False
        conflicts = self.banned.get(cat, ())
        return not any(c in conflicts for c in cats)

    @staticmethod
    def add(box, key, item):
        box[0] += item["w"]
        box[1] += item["v"]
        box[2][item["cat"]] = box[2].get(item["cat"], 0) + 1
        box[3].append(key)

    def insert(self, bins, keys, rng, noise):
        """Best fit: each item goes where it leaves the least slack, else into a new bin."""
        order = sorted(keys, key=lambda k: -self.size[k] * rng.uniform(1 - noise, 1 + noise))
        for key in order:
            item = self.items[key]
            best, best_slack = None, None
            for box in bins:
                if self.fits(box, key):
                    slack = max((self.wc - box[0] - item["w"]) / self.wc, (self.vc - box[1] - item["v"]) / self.vc)
                    slack -= .15 * (item["cat"] in box[2])
                    if best is None or slack < best_slack:
                        best, best_slack = box, slack
            if best is None:
                best = [0, 0, {}, []]
                bins.append(best)
            self.add(best, key, item)
        return bins

    def score(self, bins):
        # Fewer bins first. Among equal counts, prefer fuller bins, which leaves one nearly
        # empty bin for the next move to clear.
        fill = sum(max(b[0] / self.wc, b[1] / self.vc) ** 2 for b in bins)
        return len(bins) - .05 * fill / len(bins)


def copy(bins):
    return [[b[0], b[1], dict(b[2]), list(b[3])] for b in bins]


def search(model, rng, seconds, start=None):
    bins = model.insert([], list(model.items), rng, .0) if start is None else start
    score = model.score(bins)
    best = copy(bins)
    deadline = time.monotonic() + seconds
    began = time.monotonic()
    temp0, temp1 = .02, .0005
    step = 0
    while True:
        step += 1
        if step % 16 == 0 and time.monotonic() >= deadline:
            break
        frac = min(1.0, (time.monotonic() - began) / seconds)
        temp = temp0 * (temp1 / temp0) ** frac
        candidate = copy(bins)
        k = min(len(candidate), rng.randint(2, 6))
        # Bias the destroyed bins toward the emptiest ones.
        weights = [1.0 / (0.05 + max(b[0] / model.wc, b[1] / model.vc)) for b in candidate]
        chosen = set()
        while len(chosen) < k:
            chosen.add(rng.choices(range(len(candidate)), weights)[0])
        removed = [key for i in chosen for key in candidate[i][3]]
        candidate = [b for i, b in enumerate(candidate) if i not in chosen]
        candidate = model.insert(candidate, removed, rng, .35)
        new = model.score(candidate)
        if new <= score or rng.random() < math.exp((score - new) / temp):
            bins, score = candidate, new
            if len(bins) < len(best):
                best = copy(bins)
    return best


def solve(instance, time_limit=2.0, restarts=1, seed=734):
    model = Model(instance)
    rng = random.Random(seed)
    best = None
    for _ in range(restarts):
        result = search(model, rng, time_limit / restarts)
        if best is None or len(result) < len(best):
            best = result
    return {"bins": [b[3] for b in best]}


if __name__ == "__main__":
    instance = json.loads(Path(sys.argv[1]).read_bytes())
    Path(sys.argv[2]).write_text(json.dumps(solve(instance, 16.0)))
