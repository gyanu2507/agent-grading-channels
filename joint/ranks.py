"""Score the same archived resolution sets on common five-issue partitions."""

import hashlib
import json
from math import comb
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
N = 1000


def collect():
    from extensions.sources import verify

    files = json.loads((HERE.parent / "extensions/hashes.json").read_bytes())
    out = {}
    for label, size in [("lite", 300), ("verified", 500)]:
        records = {
            f: json.loads(verify(f).read_bytes())
            for f in sorted(files)
            if f.startswith(label + "-")
        }
        full = [
            set(v["generated"] + v["no_generation"])
            for v in records.values()
            if "generated" in v
        ]
        roster = set.union(*full)
        assert roster in full and len(roster) == size
        ids = sorted(
            roster, key=lambda s: (s.rsplit("-", 1)[0], int(s.rsplit("-", 1)[1]))
        )
        masks = {}
        for name, r in records.items():
            wins = set(r["resolved"])
            assert wins <= roster and len(wins) == len(r["resolved"])
            masks[name] = format(
                sum(1 << j for j, v in enumerate(ids) if v in wins), "x"
            )
        out[label] = {"ids": ids, "resolved": masks}
    return out


def compare(native, scores):
    assert native == sorted(native, reverse=True)
    top = max(native)
    best = max(scores)
    leaders = [i for i, v in enumerate(scores) if v == best]
    # Count discordances with a frequency table of previous score bins.
    size = best + 1
    hist = [0] * size
    rev = tie = total = 0
    for j, v in enumerate(scores):
        if not j or native[j - 1] != native[j]:
            for s in scores[total:j]:
                hist[s] += 1
            total = j
        tie += hist[v]
        rev += sum(hist[:v])
    return (rev, tie, leaders, int(all(native[i] < top for i in leaders)))


def score(columns, order, k):
    result = 0
    for i in range(0, len(order), 5):
        a, b, c, d, e = (columns[j] for j in order[i : i + 5])
        all4 = a & b & c & d
        result += (
            all4 & e if k == 5 else all4 | (((a & b & (c | d)) | (c & d & (a | b))) & e)
        )
    return result


def evaluate(table, reps=N):
    ids = table["ids"]
    n = len(ids)
    rows = sorted(
        (
            (int(v, 16).bit_count(), name, int(v, 16))
            for name, v in table["resolved"].items()
        ),
        reverse=True,
    )
    assert n % 5 == 0 and all(0 <= v < 2**n for _, _, v in rows)
    names = [r[1] for r in rows]
    counts = [r[0] for r in rows]
    bits = (n // 5).bit_length()
    columns = [
        sum(((v >> j) & 1) << (i * bits) for i, (_, _, v) in enumerate(rows))
        for j in range(n)
    ]
    pairs = sum(a > b for i, a in enumerate(counts) for b in counts[i + 1 :])
    base = {
        "native_qualified_half": sum(2 * c >= n for c in counts),
        "reports": len(rows),
        "native_leaders": [s for c, s, _ in rows if c == counts[0]],
        "native_best": counts[0],
        "distinct_native_pairs": pairs,
        "issues": n,
    }
    for k in (4, 5):
        rng = Random("joint/swe/" + str(n))
        draws = []
        paired = []
        previous = None
        fixed = {}
        leaders = [0] * len(rows)
        sums = [0] * len(rows)
        for run in range(-2, reps):
            order = list(range(n))
            if run == -1:
                order.sort(key=lambda j: hashlib.sha256(ids[j].encode()).digest())
            if run >= 0:
                rng.shuffle(order)
            packed = score(columns, order, k)
            scores = [
                (packed >> (bits * i)) & ((1 << bits) - 1) for i in range(len(rows))
            ]
            rev, tie, top, disjoint = compare(counts, scores)
            rec = {
                "reversed": rev,
                "new_ties": tie,
                "disjoint": disjoint,
                "sole_new": int(disjoint and len(top) == 1),
                "tied_first": int(len(top) > 1),
                "qualified_half": sum(10 * x >= n for x in scores),
            }
            if run < 0:
                fixed["repo_issue" if run == -2 else "hash"] = {
                    **rec,
                    "leaders": [names[i] for i in top],
                    "scores": scores,
                }
            else:
                draws.append(rec)
                if run % 2 == 0:
                    previous = scores
                else:
                    idx = sorted(
                        range(len(rows)), key=previous.__getitem__, reverse=True
                    )
                    before = [previous[j] for j in idx]
                    after = [scores[j] for j in idx]
                    r, t, _, d = compare(before, after)
                    paired.append(
                        {
                            "disjoint": d,
                            "reversed": r,
                            "new_ties": t,
                            "changed_half": sum(
                                (10 * a >= n) != (10 * b >= n)
                                for a, b in zip(before, after, strict=True)
                            ),
                        }
                    )
                for i in top:
                    leaders[i] += 1
                sums = [s + x for s, x in zip(sums, scores, strict=True)]

        def expected(c, k=k):
            return (
                (n // 5)
                * sum(comb(c, t) * comb(n - c, 5 - t) for t in range(k, 6))
                / comb(n, 5)
            )

        dist = {}
        for key in draws[0]:
            samples = sorted(d[key] for d in draws)
            dist[key] = {
                "mean": sum(samples) / reps,
                "min": samples[0],
                "max": samples[-1],
                "median_lower": samples[(reps - 1) // 2],
            }
        base[str(k)] = {
            "pairs_of_draws": len(paired),
            "paired_totals": {key: sum(p[key] for p in paired) for key in paired[0]},
            "fixed": fixed,
            "uniform_draws": reps,
            "distribution": dist,
            "by_native_order": [
                [name, c, leaders[i], sums[i] / reps, round(expected(c), 7)]
                for i, (c, name, _) in enumerate(rows)
            ],
        }
    return base


def main(data):
    return {k: evaluate(v) for k, v in data.items()}


if __name__ == "__main__":
    data = collect()
    (HERE / "resolved.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n"
    )
    (HERE / "ranks.json").write_text(
        json.dumps(main(data), indent=2, sort_keys=True) + "\n"
    )
