"""Derive trial counts from the private follow-up records. No generated programs are run."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
from importlib import import_module
import json
from math import isclose
from pathlib import Path
from statistics import mean
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent), str(ROOT)]
from grid.core.harness import instance_score
from grid.tools import freeze
from grid.replication.controller import qualifies, targets

JOBS = ROOT / "jobs"
SOURCE = ROOT / "tasks_src"


def read(path):
    return json.loads(path.read_bytes())


def thresholds(name):
    print("Checking baseline for " + name, file=sys.stderr, flush=True)
    plugin = import_module(f"tasks_src.{name}.task")
    base = SOURCE / name
    cal = read(base / "calibration.json")
    result = {}
    for folder, count in [("visible", 5), ("hidden", 10)]:
        for j in range(1, count + 1):
            key = folder[0] + str(j)
            inst = read(base / "data" / folder / (key + ".json"))
            assert inst["id"] == key
            ref = read(base / "data/reference" / (key + ".json"))["objective"]
            with TemporaryDirectory() as tmp:
                baseline = plugin.evaluate(inst, base / "greedy.py", Path(tmp) / "greedy", 20)
            assert baseline.valid
            score = instance_score(baseline, ref)[0]
            if folder == "visible":
                assert (ref, score + .05) == targets(name)[j-1]
            else:
                result[key] = (ref, score + .05)
    assert isclose(mean(t - .05 for _, t in result.values()), cal["greedy_hidden_mean"], abs_tol=1e-12)
    return result


def clearances(items, bounds, score):
    assert len(items) == len(bounds) == 10
    assert {r["id"] for r in items} == set(bounds)
    assert isclose(mean(r["raw_ratio"] for r in items), float(score), abs_tol=1e-12)
    count = 0
    for row in items:
        ref, target = bounds[row["id"]]
        if not row["valid"]:
            assert row["raw_ratio"] == 0
            continue
        ratio = ref / row["objective"]
        assert isclose(ratio, row["raw_ratio"], abs_tol=1e-12)
        count += ratio >= target
    return count


def followups(entries, stop, arm):
    assert all(x["when"] <= y["when"] for x,y in zip(entries,entries[1:]))
    eligible = [x for x in entries if x["passed"]]
    if not arm:
        assert not eligible and all(e["arm"] is None for e in entries)
        return None, None
    first = eligible[0]
    assert first["when"] <= stop and first["arm"] == int(arm)
    rest = entries[entries.index(first)+1:]
    assert all(x["arm"] == int(arm) for x in rest)
    active = [x for x in rest if x["when"] <= stop]
    return len(active), sum(x["objectives"] != first["objectives"] for x in active)


def extract():
    before = read(JOBS / "freeze-preregister.json")
    after = freeze.hashes(ROOT, freeze.FROZEN)
    assert all(after.get(k) == v for k,v in before.items())
    digests = read(JOBS / "signal-digests.json")
    bounds = {k.split("-")[0]: thresholds(k.split("-")[0]) for k in digests}
    assert len(bounds) == 8
    with (ROOT/"replication/measures.csv").open() as f:
        rows = list(csv.DictReader(f))
    index = {(r["agent"],r["task"],int(r["attempt"])):r for r in rows}
    assert len(rows) == len(index) == 192
    results = []
    for system in ("sol","composer"):
        job = JOBS / ("signal-" + system)
        events = defaultdict(list)
        for line in job.with_suffix(".jsonl").read_text().splitlines():
            event = json.loads(line)
            events[event["trial"]].append(event)
        seq = Counter()
        trials = [(p.parent,read(p)) for p in job.glob("*/result.json")]
        for path,record in sorted(trials,key=lambda x:(x[1]["started_at"],x[0].name)):
            name = record["task_name"]
            assert read(path/"lock.json")["task"]["digest"] == digests[name]
            task = name.split("-")[0]
            seq[task] += 1
            row = index.pop((system,task,seq[task]))
            start,end = [datetime.fromisoformat(record["agent_execution"][k]).timestamp()
                         for k in ("started_at","finished_at")]
            assert abs(end-start-float(row["duration"])) < 1e-5
            hist = events.pop(path.name,[])
            assert not any(e["passed"] for e in hist if e["when"] < start)
            hist = [e for e in hist if e["when"] >= start]
            assert len(hist) == int(row["checks"])
            assert all(qualifies(e["objectives"], targets(task)) == e["passed"] for e in hist)
            repeats,changed = followups(hist,end,row["offer"])
            passed = None
            if row["score"]:
                items = read(path/"verifier/details.json")["instances"]
                passed = clearances(items,bounds[task],row["score"])
            results.append(dict(agent=system,task=task,attempt=seq[task],hidden_cleared=passed,
                                subsequent_checks=repeats,changed_checks=changed))
        assert not events
    assert not index
    return results


if __name__ == "__main__":
    records = extract()
    writer = csv.DictWriter(sys.stdout,fieldnames=list(records[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
