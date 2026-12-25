"""Bound repair effects with incomplete archives and one mismatched prompt."""

import json
from collections import Counter
from itertools import combinations

from joint import native

from . import archives
from .sources import HERE, URLS, path

REPAIRS = {374, 1627, 3369, 3371, 3718}


def score():
    src = native.sources()
    rows = list(map(json.loads, src["input_data.jsonl"].splitlines()))
    registry, run = archives.strict(src)
    # Use precisely the common deterministic prompts in both Google releases.
    selected = [
        r
        for r in rows
        if set(r["instruction_id_list"]) <= set(registry)
        and r["key"] not in [1129, 2785]
    ]
    assert len(selected) == 385
    out = {}
    for url in URLS:
        if url.split("/")[4] not in archives.COLS:
            continue
        answers, meta = archives.read_answers(url, rows)
        assert meta.get("duplicates", 0) == 0
        marks = {}
        for r in selected:
            k = r["key"]
            if k not in answers:
                raise ValueError("Unmatched common prompt")
            a = answers[k]
            if not isinstance(a, str) or not a.strip():
                marks[str(k)] = None
            elif k in REPAIRS:
                marks[str(k)] = int(archives.evaluate(run, r, a)[1])
            else:
                marks[str(k)] = int(all(run(r, a)))
        out[path(url).stem] = marks
    return out


def intervals(marks):
    common = [x for k, x in marks.items() if int(k) not in REPAIRS]
    gains = [x for k, x in marks.items() if int(k) in REPAIRS]
    return (
        common.count(1),
        len(common) - common.count(0),
        gains.count(1),
        len(gains) - gains.count(0),
    )


def classify(first, second):
    a, b, c, d = first
    e, f, g, h = second
    # Missing unchanged responses affect both versions together.
    small, large = a - f, b - e
    lo, hi = c - h, d - g
    possible_ab = small <= -1 and min(-1, large) + hi >= 1
    possible_ba = large >= 1 and max(1, small) + lo <= -1
    certain = (large < 0 and small + lo > 0) or (small > 0 and large + hi < 0)
    guaranteed_order = small > 0 and small + lo > 0 or large < 0 and large + hi < 0
    return bool(possible_ab or possible_ba), bool(certain), bool(guaranteed_order)


def tally(records):
    count = Counter()
    flips = []
    bounds = {name: list(intervals(m)) for name, m in records.items()}
    for x, y in combinations(bounds, 2):
        possible, certain, ordered = classify(bounds[x], bounds[y])
        count["pairs"] += 1
        count["could_reverse"] += possible
        count["must_reverse"] += certain
        count["strict_same_for_all"] += ordered
        if possible:
            flips.append([x, y])
    return {"counts": dict(count), "bounds": bounds, "possible_pairs": flips}


def report(records):
    assert len(records) == 41 and len({tuple(sorted(m)) for m in records.values()}) == 1
    assert all(
        len(m) == 385
        and REPAIRS <= {int(k) for k in m}
        and set(m.values()) <= {None, 0, 1}
        for m in records.values()
    )
    result = {}
    for missing in sorted(
        {0, 19, 385} | {list(row.values()).count(None) for row in records.values()}
    ):
        group = {
            name: r
            for name, r in records.items()
            if list(r.values()).count(None) <= missing
        }
        scores = {}
        for name, m in group.items():
            low, _, gain, _ = intervals(m)
            scores[name] = [low, low + gain]
        result[str(missing)] = {
            "n": len(group),
            "observed_only_missing_as_failure": archives.compare(scores),
            **tally(group),
        }
    return result


if __name__ == "__main__":
    data = score()
    for name, payload in [("partial", data), ("bounds", report(data))]:
        (HERE / (name + ".json")).write_text(
            json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n"
        )
