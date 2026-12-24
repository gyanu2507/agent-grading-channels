"""Build anonymous aggregates from existing grades. No solver or model execution."""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from live.analysis import HERE, HOME, ROOT, allocation, read, sha


def benchmark(programs):
    assert len(programs) == 4
    for p in programs:
        assert len(p["visible"]) == 5 and len(p["hidden"]) == 10
        assert all(0 < v <= 1 for v in p["visible"] + p["hidden"])
    selected = max(range(4), key=lambda i: mean(programs[i]["visible"]))
    strongest = [
        max(scores) for scores in zip(*(p["hidden"] for p in programs), strict=True)
    ]
    return selected, strongest


def collect(bank):
    measures = read(HERE / "measures.json")
    allocation(measures)
    public = read(ROOT / "decision/cases.json")
    jobs = {}
    for p in sorted(HOME.glob("batch?/*/result.json")):
        name = read(p)["task_name"]
        slot = (name[:-1], int(p.parent.parent.name[-1]), "ab".index(name[-1]))
        assert slot not in jobs
        jobs[slot] = p.parent
    affected = read(ROOT / "external/unconstrained.json")["affected_cases"]
    omit = set(affected["visible"] + affected["hidden"])
    cases = {}
    inputs = {}
    for family in ("bpp", "tsp"):
        raw = read(bank / f"{family}.json")
        assert len(raw["cases"]) == 16 and raw["task"] == family
        values = defaultdict(list)
        signatures = {}
        vsets = {}
        hsets = {}
        visible = set()
        for i, case in enumerate(raw["cases"]):
            name = f"{family}{i:02}"
            origin = public[f"{family}/{i}"]
            programs = case["programs"]
            assert case["index"] == i
            assert [p["id"] for p in programs] == origin["program_ids"]
            assert [mean(p["hidden"]) for p in programs] == origin["grades"]
            chosen, best = benchmark(programs)
            cases[name] = {"visible_choice": chosen, "best_per_input": mean(best)}
            folder = HOME / "cases" / name
            vsets[name] = {
                sha(f) for f in (folder / "environment/app/visible").glob("*.json")
            }
            assert len(vsets[name]) == 5
            visible.update(vsets[name])
            costs = read(HOME / "expected" / f"{name}.json")
            links = {}
            for j in range(10):
                key = f"h{j + 1}"
                path = f"tests/hidden/{key}.json"
                identity = sha(folder / path)
                ref = read(folder / "tests/reference" / f"{key}.json")["objective"]
                assert ref / costs[key] == programs[0]["hidden"][j]
                signature = (ref, *(p["hidden"][j] for p in programs[1:]))
                assert signatures.setdefault(identity, signature) == signature
                links[key] = (identity, ref, programs[0]["hidden"][j], best[j])
            assert len({x[0] for x in links.values()}) == 10
            hsets[name] = {x[0] for x in links.values()}
            assert hsets[name].isdisjoint(vsets[name])
            group = [r for r in measures if r["case"] == name]
            assert len(group) == 6
            for r in group:
                w = r["wave"]
                slot = r["slot"]
                path = jobs.pop((name, w, slot))
                hidden = read(path / "verifier/details.json")["instances"]
                assert len(hidden) == 10 and {h["id"] for h in hidden} == set(links)
                scores = []
                for h in hidden:
                    key = h["id"]
                    identity, ref, start, target = links[key]
                    trial = HOME / f"tasks{w}" / (name + "ab"[slot])
                    assert sha(trial / f"tests/hidden/{key}.json") == identity
                    assert (
                        read(trial / f"tests/reference/{key}.json")["objective"] == ref
                    )
                    assert h["valid"] and h["objective"] >= ref
                    score = ref / h["objective"]
                    scores.append(score)
                    values[identity].append((name, score - start, score - target))
                assert mean(scores) == r["final"]
        overlap = visible.intersection(values)
        assert len(overlap) == int(family == "tsp")
        for phase, sets in [("visible", vsets), ("hidden", hsets)]:
            assert sorted(n for n, s in sets.items() if overlap.intersection(s)) == [
                n for n in affected[phase] if n.startswith(family)
            ]
        inputs[family] = {}
        for label, excluded in [("original", set()), ("strict", omit)]:
            summaries = []
            for v in values.values():
                subset = [(x, y) for name, x, y in v if name not in excluded]
                if not subset:
                    continue
                assert len(subset) % 6 == 0
                summaries.append(
                    [
                        len(subset) // 6,
                        mean(x for x, y in subset),
                        mean(y for x, y in subset),
                    ]
                )
            inputs[family][label] = sorted(summaries)
    assert not jobs
    return {"cases": cases, "inputs": inputs}


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank", type=Path, default=HOME.parent / "confirm/bank")
    print(
        json.dumps(
            collect(parser.parse_args().bank), sort_keys=True, indent=2, allow_nan=False
        )
    )
