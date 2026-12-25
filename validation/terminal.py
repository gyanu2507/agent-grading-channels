"""Separate actual release comparisons from deletion of the changed tasks."""

import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction as F

from .effects import contrasts, deletion
from .sources import CACHE, HERE, PLAN


def chart():
    raw = (CACHE / "chart.tsx").read_text()
    out = {}
    for kind, n in [("agent", 14), ("task", 28)]:
        block = raw.split("const " + kind + "ComparisonData:")[1].split("];")[0]
        values = {}
        for section in re.findall(r"\{([^}]+)\}", block):
            label = re.search('label: "([^"]+)"', section)[1]
            a, b, d = [
                Decimal(re.search(k + r": ([-.0-9]+)", section)[1]) * 1000
                for k in ["tb20", "tb21", "difference"]
            ]
            assert a == int(a) and b == int(b) and abs(b - a - d) <= 1
            values[label] = [int(a), int(b), int(d)]
        assert len(values) == n
        out[kind] = values
    return out


def build():
    seen = defaultdict(dict)
    meta = Counter()
    invalid = {}
    for i, job in enumerate(PLAN["jobs"]):
        file = CACHE / f"job{i:03d}.json"
        folder = job.split("/")[3]
        if i == 141:
            invalid[folder] = "missing job result"
            continue
        data = json.loads(file.read_bytes())
        results = data.get("stats", {}).get("evals", {})
        if not results:
            invalid[folder] = "no trial lists"
            continue
        assert len(results) == 1
        name, r = next(iter(results.items()))
        if "2.1" in job or "terminal-bench-2-1" in name:
            invalid[folder] = "version 2.1"
            continue
        groups = r["reward_stats"]["reward"]
        assert set(groups) <= {"0.0", "1.0"}
        yes = set(groups.get("1.0", []))
        no = set(groups.get("0.0", []))
        exc = {t for v in r["exception_stats"].values() for t in v}
        assert not yes & no
        meta["reported_total_discrepancy_jobs"] += (
            len(yes | no | exc) != data["n_total_trials"]
        )
        meta["jobs"] += 1
        for trial in sorted(yes | no | exc):
            status = (
                "pass_exception"
                if trial in yes & exc
                else "pass"
                if trial in yes
                else "fail"
                if trial in no
                else "exception_only"
            )
            if trial in seen[folder]:
                meta["duplicate_names"] += 1
                assert status == seen[folder][trial]
            seen[folder][trial] = status
    assert not set(invalid) & seen.keys()
    table = {}
    for k, v in seen.items():
        t = defaultdict(Counter)
        for trial, status in v.items():
            task, sep, _ = trial.rpartition("__")
            assert sep
            t[task][status] += 1
        table[k] = {
            task: [x["pass"], x["pass_exception"], x["fail"], x["exception_only"]]
            for task, x in t.items()
        }
    return {"table": table, "invalid": invalid, "audit": dict(meta), "chart": chart()}


def actual(src):
    agents = src["agent"]
    tasks = src["task"]
    names = sorted(agents)
    result = contrasts(
        names, [agents[n][0] for n in names], [agents[n][1] for n in names], 1000, 1000
    )

    def stats(d):
        return {
            "up": sum(a < b for a, b, _ in d.values()),
            "down": sum(a > b for a, b, _ in d.values()),
            "tie": sum(a == b for a, b, _ in d.values()),
            "zero_to_positive": sum(a == 0 < b for a, b, _ in d.values()),
            "rounded_delta_disagreements": sum(b - a != v for a, b, v in d.values()),
            "mean_change_points": round(
                sum(b - a for a, b, _ in d.values()) / (10 * len(d)), 6
            ),
        }

    return {"systems": stats(agents), "tasks": stats(tasks), "ranking": result}


def evaluate(src, merge=False, penalize=False, reps=2000):
    table = src["table"]
    occurrences = Counter(k for t in table.values() for k in t)
    ids = sorted(k for k, n in occurrences.items() if 2 * n >= len(table))
    assert len(ids) == 89 and set(src["chart"]["task"]) <= set(ids)
    names = []
    missing = {}
    totals = Counter()
    scores = []
    for name, record in sorted(table.items()):
        t = record.copy()
        if merge and "install-windows-3-11" in t:
            assert "install-windows-3.11" not in t
            t["install-windows-3.11"] = t.pop("install-windows-3-11")
        if not set(ids) <= t.keys():
            missing[name] = sorted(set(ids) - t.keys())
            continue
        names.append(name)
        scores.append(
            [F(t[k][0] + (0 if penalize else t[k][1]), sum(t[k])) for k in ids]
        )
        for k in ids:
            totals["trials"] += sum(t[k])
            totals["pass_and_exception"] += t[k][1]
            totals["exception_only"] += t[k][3]
    idx = [i for i, k in enumerate(ids) if k in src["chart"]["task"]]
    assert len(idx) == 28
    rows = list(zip(*scores, strict=True))
    result = deletion(names, rows, idx, seed=251226, reps=reps)
    result["meta"] = {
        "n": len(names),
        "missing": missing,
        "unrecognized": sorted(set(occurrences) - set(ids)),
        **totals,
    }
    return result


def study(src):
    return {
        "published": actual(src["chart"]),
        "removed": evaluate(src),
        "normalize_windows": evaluate(src, merge=True, reps=0),
        "exception_overrides": evaluate(src, penalize=True, reps=0),
    }


def supplemental():
    from .sources import supplemental_urls

    extra = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
    folders = json.loads((HERE / "folders.json").read_text())
    for file, _ in supplemental_urls():
        key, idx = file[5:-5].split("-")
        trial = json.loads((CACHE / file).read_bytes())
        folder = PLAN["jobs"][int(key)].split("/")[3]
        name = trial["trial_name"]
        task = trial["task_name"]
        assert name == folders[key][int(idx)] and task == name.rsplit("__", 1)[0]
        assert trial["source"] == "terminal-bench"
        assert trial["task_id"]["git_url"].endswith("/terminal-bench-2.git")
        outcome = trial["verifier_result"]
        exception = bool(trial["exception_info"])
        if outcome is None:
            assert exception
            status = 3
        else:
            reward = outcome["rewards"]["reward"]
            assert reward in (0, 1)
            status = int(exception) if reward else 2
        extra[folder][task][status] += 1
    assert all(len(names) == len(set(names)) == 445 for names in folders.values())
    return {folder: dict(t) for folder, t in extra.items()}


def paired(chart):
    agents = chart["agent"]
    records = []
    for name, (a, b, _) in sorted(agents.items()):
        if not name.endswith(" (Terminus 2)"):
            continue
        model = name.removesuffix(" (Terminus 2)")
        (other,) = [n for n in agents if n.startswith(model + " (") and n != name]
        x, y, _ = agents[other]
        records.append([model, other, (x - a) / 10, (y - b) / 10])
    assert len(records) == 7
    common = [r[0] + " (Terminus 2)" for r in records]
    return {
        "within_model_gaps": records,
        "reversals": sum(a * b < 0 for _, _, a, b in records),
        "common_harness": contrasts(
            common,
            [agents[n][0] for n in common],
            [agents[n][1] for n in common],
            1000,
            1000,
        ),
    }
