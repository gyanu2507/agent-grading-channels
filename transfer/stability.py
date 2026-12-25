"""Exact rank sensitivity to common repair choices and random checker arguments."""

import json
from collections import Counter
from itertools import combinations, product

from . import archives
from .sensitivity import frontier
from .sources import CACHE, HERE, URLS, historical_rows, path, revised


def crosscheck(data):
    rows = historical_rows()
    answers = data["outcomes"]
    fixed = {
        r["key"]: r
        for r in map(
            json.loads, (CACHE / "ifeval_original_fix.jsonl").read_text().splitlines()
        )
    }
    registry, run = archives.strict(revised())
    same = [
        r
        for r in rows
        if set(r["instruction_id_list"]) <= set(registry) and r == fixed.get(r["key"])
    ]
    assert 1129 in [r["key"] for r in same]
    ids = [r["key"] for r in same if r["key"] != 1129]
    passed = {}
    for url in URLS:
        name = path(url).stem
        if name not in answers:
            continue
        old, _ = archives.read_answers(url, rows)
        passed[name] = [r["key"] for r in same if all(run(r, old[r["key"]]))]
    assert set(passed) == set(answers)
    return {"shared_excluding_1129": ids, "revised_passed": passed}


def versions(data, new):
    keys = set(new["shared_excluding_1129"])
    names = data["outcomes"]
    diffs = Counter()
    counts = {}
    for name, entry in names.items():
        old = set(entry["passed"]) & keys
        revised_set = set(new["revised_passed"][name]) & keys
        counts[name] = [len(old), len(revised_set)]
        diffs.update(old ^ revised_set)
    flexibility = frontier(
        {n: set(e["passed"]) & keys for n, e in names.items()},
        {n: set(e) & keys for n, e in new["revised_passed"].items()},
    )
    return {
        "flexibility": flexibility,
        "shared": len(keys),
        "different": sum(diffs.values()),
        "keys": {str(k): v for k, v in sorted(diffs.items())},
        "comparison": archives.compare(counts),
        "scores": counts,
    }


def exact(entries):
    keys = sorted(next(iter(entries.values()))["cases"])
    scores = {name: len(e["passed"]) for name, e in entries.items()}
    letters = {
        name: tuple(sorted(set(e["letter_1129"]))) for name, e in entries.items()
    }
    ranges = {name: [len(scores), 1] for name in scores}
    uncertain = []
    for a, b in combinations(scores, 2):
        gap = scores[a] - scores[b]
        diffs = [
            int(entries[a]["cases"][k][1]) - int(entries[b]["cases"][k][1])
            for k in keys
        ]
        lo = gap + sum(min(0, v) for v in diffs) + min(letters[a]) - max(letters[b])
        hi = gap + sum(max(0, v) for v in diffs) + max(letters[a]) - min(letters[b])
        if lo <= 0 <= hi:
            uncertain.append([a, b, lo, hi])
    variants = []
    for outcomes in product(*letters.values()):
        base = {
            name: scores[name] + v for name, v in zip(scores, outcomes, strict=True)
        }
        for subset in product([0, 1], repeat=len(keys)):
            counts = {
                name: [
                    base[name],
                    base[name]
                    + sum(
                        active * entries[name]["cases"][k][1]
                        for k, active in zip(keys, subset, strict=True)
                    ),
                ]
                for name in scores
            }
            for name, (_, v) in counts.items():
                rank = 1 + sum(u > v for _, u in counts.values())
                ranges[name] = [min(rank, ranges[name][0]), max(rank, ranges[name][1])]
            if all(subset):
                variants.append(archives.compare(counts)["tally"])
    return {
        "number_of_random_patterns": len(variants),
        "all_five_tallies": variants,
        "attainable_ranks": ranges,
        "not_strictly_separated": uncertain,
        "random_pass_numerators": {
            n: sum(e["letter_1129"])
            for n, e in entries.items()
            if any(e["letter_1129"])
        },
        "literal_passes": [n for n, e in entries.items() if e["literal_1129"]],
    }


def report(data, new=None):
    ans = archives.analyze(data)
    ans["random_and_subset_bounds"] = exact(data["outcomes"])
    if new is not None:
        ans["shared_grader_comparison"] = versions(data, new)
    return ans


def save():
    for file in ("answers", "historical"):
        data = json.loads((HERE / (file + ".json")).read_text())
        new = None
        if file == "historical":
            new = crosscheck(data)
            (HERE / "version.json").write_text(
                json.dumps(new, separators=(",", ":"), sort_keys=True) + "\n"
            )
        out = report(data, new)
        (HERE / (file + "_report.json")).write_text(
            json.dumps(out, sort_keys=True, separators=(",", ":")) + "\n"
        )


if __name__ == "__main__":
    save()
