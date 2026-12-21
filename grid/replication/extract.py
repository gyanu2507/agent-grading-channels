"""Export only derived measures. Check assignments against the host ledger."""
from datetime import datetime
import csv
import json
from pathlib import Path
import sys
from statistics import mean
from collections import Counter, defaultdict
from controller import ROOT, qualifies, targets

sys.path.insert(0, str(ROOT))
from tools import headroom


def extract(agent, job, ledger, digests):
    counts = Counter()
    rows = []
    by_trial = defaultdict(list)
    for line in ledger.read_text().splitlines():
        entry = json.loads(line)
        by_trial[entry["trial"]].append(entry)
    trials = [(p.parent, json.loads(p.read_bytes())) for p in job.glob("*/result.json")]
    for folder, record in sorted(trials, key=lambda pair: (pair[1]["started_at"], pair[0].name)):
        name = record["task_name"]
        task, version = name.split("-")
        assert version == "signal"
        assert json.loads((folder / "lock.json").read_bytes())["task"]["digest"] == digests[name]
        info = record["agent_info"]
        assert (info["name"], info["model_info"]["name"].split("/")[-1]) == headroom.AGENTS[agent]
        error = (record.get("exception_info") or {}).get("exception_type")
        assert error in (None, "AgentTimeoutError"), (name, error)
        execution = record["agent_execution"]
        start, end = [datetime.fromisoformat(execution[k]).timestamp() for k in ("started_at", "finished_at")]
        counts[task] += 1
        details = json.loads((folder / "verifier/details.json").read_bytes())
        assert len(details["instances"]) == 10 and not details["resumed"]
        score = mean(i["raw_ratio"] for i in details["instances"])
        assert abs(score - record["verifier_result"]["rewards"]["reward"]) <= .000050001
        entries = by_trial.pop(folder.name, [])
        first = arm = None
        received = 0
        for e in entries:
            assert start <= e["when"] <= end
            assert qualifies(e["objectives"], targets(task)) == e["passed"]
            if e["passed"] and first is None:
                first, arm = e["when"], e["arm"]
                assert arm in (0, 1)
                received = int((folder / "agent" / ("received-" + e["token"])).is_file())
            assert arm == e["arm"] and e["reply"] == int(e["passed"] and arm == 1)
        rows.append(dict(agent=agent, task=task, attempt=counts[task], checks=len(entries),
                         offer=arm, received=received if arm is not None else None,
                         elapsed=end-first if first else None, duration=end-start,
                         timeout=int(bool(error)), score=score))
    if by_trial:
        raise ValueError("Review assignments in incomplete or retried trials before analysis")
    assert counts == Counter({name.split("-")[0]: 12 for name in digests})
    return rows


if __name__ == "__main__":
    jobs = ROOT / "jobs"
    digests = json.loads((jobs / "signal-digests.json").read_bytes())
    rows = []
    for agent in ("sol", "composer"):
        job = jobs / ("signal-" + agent)
        rows.extend(extract(agent, job, job.with_suffix(".jsonl"), digests))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
