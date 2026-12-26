"""Exact conditional assignment tests for binary outcomes and signed contrasts."""

import json
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb
from statistics import mean

from .extract import HERE, ROOT, indicators, measures

FAMILY = ("word", "other", "literal", "signed")


def panels(records, version="native"):
    lookup = {k: measures(k) for k in ("replication", "confirm", "live")}
    data = defaultdict(list)
    affected = json.loads((ROOT / "external/unconstrained.json").read_text())[
        "affected_cases"
    ]
    omit = set(affected["visible"] + affected["hidden"])
    for entry in records:
        study = entry["study"]
        i, j, k = entry["key"]
        row = lookup[study].pop((i, j, k))
        y = {
            key: (entry if version == "native" else entry[version])[key]
            for key in indicators("")
        }
        if study == "live":
            arm = row["pass"]
            assert row["status"] == "complete"
            group = (i, j)
            labels = ["live", j[:3]]
            if j not in omit:
                labels.append("clean")
            elapsed = row["elapsed"]
        else:
            arm = int(row["offer"])
            group = (study, i, j)
            labels = ["pooled", study, i]
            if study == "replication" and i == "sol":
                labels.append("early_sol")
            y["recheck"] = int(entry["checks_after"] > 0)
            y["on_time"] = int(entry["checks_after"] > entry["late"])
            elapsed = float(row["elapsed"])
            if int(row["timeout"]) or row.get("interruption") == "execution":
                if row.get("interruption") == "execution":
                    assert elapsed > 120
                elapsed = float("inf")
        y["rapid"] = int(elapsed <= 90)
        y["signed"] = y["word"] - y["rapid"]
        assert y["word"] == int(bool(y["other"] or y["literal"]))
        for label in labels:
            data[label].append((group, arm, y, elapsed))
    assert all(not v for v in lookup.values())
    assert [len(data[k]) for k in ("pooled", "sol", "composer", "live", "clean")] == [
        278,
        244,
        34,
        192,
        138,
    ]
    return data


def strata(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r[0]].append(r)
    return list(groups.values())


def ways(values, m):
    n = len(values)
    assert 0 <= m <= n and set(values) <= {-1, 0, 1}
    a, b = values.count(-1), values.count(1)
    c = n - a - b
    counts = Counter()
    for i in range(min(m, a) + 1):
        for j in range(max(0, m - i - c), min(b, m - i) + 1):
            counts[j - i] += comb(a, i) * comb(b, j) * comb(c, m - i - j)
    assert sum(counts.values()) == comb(n, m)
    return counts


def exact(rows, key):
    distribution = {0: 1}
    expected = weight = Fraction(0)
    total = 0
    n = 0
    for group in strata(rows):
        values = [r[2][key] for r in group]
        m = sum(r[1] for r in group)
        expected += Fraction(m * sum(values), len(group))
        weight += Fraction(m * (len(group) - m), len(group))
        n += len(group) if 0 < m < len(group) else 0
        total += sum(r[1] * r[2][key] for r in group)
        nxt = Counter()
        for a, b in ways(values, m).items():
            for v, count in distribution.items():
                nxt[v + a] += count * b
        distribution = nxt
    size = sum(distribution.values())
    extreme = sum(
        c for s, c in distribution.items() if abs(s - expected) >= abs(total - expected)
    )
    cells = [[r[2][key] for r in rows if r[1] == a] for a in (1, 0)]
    return {
        "arms": [[sum(x), len(x)] for x in cells],
        "raw": mean(cells[0]) - mean(cells[1]),
        "overlap": n,
        "weighted": float((total - expected) / weight) if weight else None,
        "p": extreme / size,
        "tail": [extreme, size],
    }


def holm(tests):
    ordered = sorted(tests, key=lambda k: Fraction(*tests[k]["tail"]))
    prev = Fraction(0)
    out = {}
    for j, k in enumerate(ordered):
        prev = max(
            prev, min(Fraction(1), (len(tests) - j) * Fraction(*tests[k]["tail"]))
        )
        out[k] = float(prev)
    return out


def report(records):
    groups = panels(records)
    out = {
        k: {metric: exact(v, metric) for metric in v[0][2]} for k, v in groups.items()
    }
    out["holm"] = holm(
        {k + "_" + m: out[k][m] for k in ("pooled", "live") for m in FAMILY}
    )
    for v in ("final", "trajectory"):
        out[v] = {
            k: {m: exact(rows, m) for m in FAMILY}
            for k, rows in panels(records, v).items()
            if k in ("pooled", "composer", "replication")
        }
    return out


def read():
    return json.loads((HERE / "records.json").read_text())
