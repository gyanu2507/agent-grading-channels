"""An untouched 100-job series, using the earlier budget allocation protocol."""

import json
from fractions import Fraction
from itertools import combinations

from calibration import fresh, policies
from joint.grouping import conditional

from .sources import CACHE, HERE


def generate():
    values = list(map(int, (CACHE / "wt100.txt").read_text().split()))
    assert len(values) == 125 * 300
    rows = []
    for i in range(125):
        p, w, d = [
            values[offset : offset + 100]
            for offset in range(i * 300, i * 300 + 300, 100)
        ]

        def cost(x, p=p, w=w, d=d):
            elapsed = 0
            loss = 1
            for j in x:
                elapsed += p[j]
                loss += w[j] * max(0, elapsed - d[j])
            return loss

        initial = sorted(range(100), key=d.__getitem__)
        name = str(i + 1)
        cal, _ = fresh.stream("wt100", name, initial, cost, "calibration", 320)
        rows.append({"name": name, "g": cost(initial), "cal": cal})
    return rows


def expected(slots, n, k):
    return float(sum(x * p for x, p in conditional(slots, n, k).items()))


def verify_online(rows, alloc):
    used = [1] * 5
    for _ in range(15):
        candidates = []
        for j, t in enumerate(used):
            g = rows[j]["g"]
            gain = Fraction(g - rows[j]["cal"][t - 1], g)
            if gain < Fraction(1, 20):
                candidates.append((-gain / t, t, j))
        pick = min(candidates)[2] if candidates else min(range(5), key=used.__getitem__)
        used[pick] += 1
    assert alloc == used and sum(alloc) == 20
    return used


def study(rows):
    assert [r["name"] for r in rows] == [str(i) for i in range(1, 126)]
    records = []
    for i in range(0, 125, 5):
        block = rows[i : i + 5]
        allocation = verify_online(block, policies.allocate(block, "adaptive"))
        hits = [policies.hits(block, t) for t in ([4] * 5, allocation)]
        hindsight = policies.oracle(block)
        needed = [
            next((j for j, c in enumerate(r["cal"], 1) if 20 * c <= 19 * r["g"]), 21)
            for r in block
        ]
        assert (
            max(
                k
                for k in range(6)
                if any(
                    sum(needed[j] for j in ids) + 5 - k <= 20
                    for ids in combinations(range(5), k)
                )
            )
            == hindsight
        )
        assert max(hits) <= hindsight
        records.append(
            {
                "index": i // 5 + 1,
                "batches": allocation,
                "equal": hits[0],
                "adaptive": hits[1],
                "oracle": hindsight,
                "zero": sum(r["g"] == 1 for r in block),
            }
        )
    n = sum(x["equal"] for x in records)
    out = {
        "equal_inputs": n,
        "adaptive_inputs": sum(x["adaptive"] for x in records),
        "zero_positions": [r["name"] for r in rows if r["g"] == 1],
        "groups": records,
    }
    for k in (4, 5):
        out[str(k)] = {
            **{
                name: sum(x[name] >= k for x in records)
                for name in ("equal", "adaptive", "oracle")
            },
            "won": [x["index"] for x in records if x["adaptive"] >= k > x["equal"]],
            "lost": [x["index"] for x in records if x["equal"] >= k > x["adaptive"]],
            "uniform": expected([5] * 25, n, k),
            "freeze_zero": expected([5 - x["zero"] for x in records], n, k),
        }
    return out


if __name__ == "__main__":
    rows = generate()
    (HERE / "streams.json").write_text(
        json.dumps(rows, separators=(",", ":"), sort_keys=True) + "\n"
    )
    print(json.dumps(study(rows), indent=2, sort_keys=True))
