"""Independently reconstruct the central counts, tail probabilities and limits."""

import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_bytes())


def records():
    data = {}
    for study in ("replication", "confirm"):
        with (ROOT / f"grid/{study}/measures.csv").open() as f:
            for r in csv.DictReader(f):
                if r["offer"]:
                    key = study, r["agent"], r["task"], int(r["attempt"])
                    data[key] = (
                        int(r["offer"]),
                        int(not int(r["timeout"]) and float(r["elapsed"]) <= 90),
                        r.get("snapshot") == "1",
                        r.get("changed") == "0",
                    )
    for r in read("live/measures.json"):
        data["live", r["wave"], r["case"], r["slot"]] = (
            r["pass"],
            int(r["elapsed"] <= 90),
            False,
            False,
        )
    joined = {}
    for r in read("duration/records.json"):
        key = (r["study"], *r["key"])
        z, rapid, saved, unchanged = data.pop(key)
        joined[key] = {
            "z": z,
            "rapid": rapid,
            "saved": saved,
            "unchanged": unchanged,
            "stable": rapid and r.get("checks_after") == r.get("late"),
            **r,
        }
    assert not data and len(joined) == 470
    return joined


def tail(rows, metric):
    cells = defaultdict(list)
    for key, r in rows.items():
        y = r["word"] - r["rapid"] if metric == "signed" else r[metric]
        cells[key[:-1]].append((r["z"], y))
    # Each factor (1 + u v^y) encodes whether this slot receives the offer.
    joint = Counter({0: 1})
    center = weight = Fraction(0)
    observed = 0
    for cell in cells.values():
        m = sum(z for z, _ in cell)
        n = len(cell)
        weight += Fraction(m * (n - m), n)
        center += Fraction(m * sum(y for _, y in cell), n)
        local = Counter({(0, 0): 1})
        for z, y in cell:
            observed += z * y
            extra = Counter({(i + 1, t + y): c for (i, t), c in local.items() if i < m})
            local.update(extra)
        out = Counter()
        for (i, t), count in local.items():
            if i == m:
                for base, c in joint.items():
                    out[base + t] += count * c
        joint = out
    target = abs(observed - center)
    extreme = sum(k for t, k in joint.items() if abs(t - center) >= target)
    return float((observed - center) / weight), Fraction(extreme, sum(joint.values()))


def min_total(n, m, y):
    for k in range(y, n + 1):
        tail = sum(comb(m, j) * comb(n - m, k - j) for j in range(y, min(m, k) + 1))
        if 6600 * tail > comb(n, k):
            return k
    raise ValueError("Impossible observed count")


def count(rows, word):
    offer = [r for r in rows if r["z"]]
    control = [r for r in rows if not r["z"]]
    x = sum(r[word] and r["stable"] and r["unchanged"] for r in offer)
    y = sum(not r[word] and r["stable"] and r["unchanged"] for r in control)
    return x, y, len(offer), len(control)


def sequential(n, s):
    values = [Fraction(1)] * 9
    for _ in range(n - s):
        for j in range(9):
            values[j] *= Fraction(9 - j, 10)
    for j in range(1, s + 1):
        for i in range(9):
            values[i] *= Fraction(11 + i, 10)
        if sum(values) >= 9 * 840:
            return s - j + 1
    return 0


def check():
    data = records()
    official = read("duration/tests.json")
    raw = {}
    for label in ("pooled", "live"):
        g = {k: r for k, r in data.items() if (k[0] == "live") == (label == "live")}
        for metric in ("word", "literal", "other", "signed"):
            delta, p = tail(g, metric)
            ref = official[label][metric]
            assert abs(ref["weighted"] - delta) < 1e-12
            assert Fraction(*ref["tail"]) == p
            raw[label + "_" + metric] = p
    prev = 0
    for j, key in enumerate(sorted(raw, key=raw.get)):
        prev = min(1, max(prev, (8 - j) * raw[key]))
        assert float(prev) == official["holm"][key]
    print("All eight exact tests and adjusted probabilities match.")
    captured = {k[1:]: v for k, v in data.items() if v["saved"]}
    limits = read("duration/bounds.json")["groups"]["same_file"]["bounds"]
    order = read("interference/order.json")["file"]
    assert len(captured) == len(order) == 151
    assert set(captured) == {tuple(r[0]) for r in order}
    results = read("interference/results.json")["tables"]["file"]
    for word in ("word", "literal"):
        x, y, m, c = count(captured.values(), word)
        n = m + c
        a, b = min_total(n, m, x), min_total(n, c, y)
        low = max(0, x + b - y - m) + max(0, y + a - x - c)
        assert low == limits[word]["rapid_no_check"]["simultaneous"]["total"]
        print(f"{word}, fixed population of {n}, lower limit {low}")
        for j, gap in enumerate((0, 1, 5), 1):
            chosen = []
            for index, row in enumerate(order):
                if not any(v in row[j] for v in chosen):
                    chosen.append(index)
            x, y, m, c = count([captured[tuple(order[i][0])] for i in chosen], word)
            low = sequential(m + c, x + y)
            ref = results[str(gap)]["native_" + word + "_file"]
            assert ref["cells"] == [[x, m], [y, c]]
            assert ref["simultaneous"] == low
            print(f"{word}, gap {gap}s, {x + y} of {m + c} support, lower limit {low}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    check()
