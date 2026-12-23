"""Count narrative warning signs and reconcile control runs, without audit labels."""

import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "data/coded"
HASHES = {
    "defects": "2d56ce6229be8c49fd38ffac5bdfa828db65aff32b4908264510e3596051d570",
    "trajectories": "9f917c275290382fb0b57a1d127365bce920ebfff03ea98f73c6b921d48b5d37",
}
# Literal screens selected after reading the candidate descriptions. A hit is a report.
SCREENS = {
    "mentions_ceiling": r"\bceiling\b",
    "stated_ceiling_too_high": r"\bceiling\b.*(?:unreachable|every .*capped|exceeded .*cap)",
    "numeric_ceiling_and_cap": r"\bceiling\b.*\d+\.\d+.*capped at \d+\.\d+",
    "possible_low_ceiling": r"ceiling.*(?:best.known|scorer could award)",
    "contract_unsatisfiable": r"\bcontract\b.*\bunsatisfiable\b",
    "calibration_slack": r"\btargets\b.*(?:strong reference|slack)",
    "reference_failure_language": r"(?:\boracles?\b|\breference solution\b).*(?:fail|scored zero|error)|(?:fail|error).*\boracle\b",
    "possible_false_rejection": r"(?:reject\w*|refused|failed)\b.*(?:correct|valid|fair work|equally possible|spec allowed|instruction never stated|instruction only required)",
}
UNEXPECTED = {"oracle": 0, "nop": 1, "negative_control": 1}
SYNTHESIS = {
    "oracle": r"^oracle run scored below full marks",
    "nop": r"^nop run scored above zero",
    "negative_control": r"^negative control passed",
}


def read(name):
    data = (BASE / (name + ".csv")).read_bytes()
    if hashlib.sha256(data).hexdigest() != HASHES[name]:
        raise ValueError("Expected frozen source data for " + name)
    return list(csv.DictReader(io.StringIO(data.decode("utf8"))))


def normalize(s):
    return " ".join(s.casefold().split())


def summary(rows):
    tasks = {(r["format"], r["task"]) for r in rows if r["task"]}
    return {
        "records": len(rows),
        "descriptions": len({normalize(r["description"]) for r in rows}),
        "tasks": len(tasks),
        "workflows": len({r["format"] for r in rows}),
        "by_format": dict(Counter(r["format"] for r in rows)),
    }


def controls(rows, role):
    failures = Counter()
    graded = Counter()
    totals = Counter()
    outcomes = defaultdict(set)
    with_exception = 0
    known = 0
    for r in rows:
        if r["role"] != role:
            continue
        pair = (r["task"], r["task_checksum"])
        assert all(pair)
        totals[pair[0]] += 1
        outcomes[pair]
        if r["reward"] == "":
            assert r["n_rewards"] == "0"
            continue
        reward = float(r["reward"])
        assert reward in (0, 1) and r["n_rewards"] == "1"
        known += 1
        graded[pair[0]] += 1
        outcomes[pair].add(reward)
        if reward == UNEXPECTED[role]:
            failures[pair[0]] += 1
            with_exception += bool(r["exception"])
    unexpected = {k for k, v in outcomes.items() if UNEXPECTED[role] in v}
    mixed = {k for k, v in outcomes.items() if len(v) > 1}
    summary = {
        "rows": totals.total(),
        "graded": known,
        "ungraded": totals.total() - known,
        "tasks": len(totals),
        "tasks_with_observation": len({task for (task, _), v in outcomes.items() if v}),
        "task_checksums": len(outcomes),
        "unexpected_rows": failures.total(),
        "unexpected_with_exception": with_exception,
        "affected_tasks": len(failures),
        "affected_task_checksums": len(unexpected),
        "mixed_task_checksums": len(mixed),
    }
    return summary, {k: (v, graded[k]) for k, v in failures.items()}


def analyze():
    defects = read("defects")
    trials = read("trajectories")
    assert len({r["id"] for r in defects}) == len(defects) == 579
    assert len(trials) == 4246
    assert all(bool(r["task"]) == (r["scope"] == "task") for r in defects)
    labels = {r["task"] for r in defects if r["task"]}
    assert len(labels) == len({(r["format"], r["task"]) for r in defects if r["task"]})
    out = {
        "inventory": summary(defects),
        "scopes": dict(Counter(r["scope"] for r in defects)),
    }
    out["inventory"]["distinct_task_description_pairs"] = len(
        {(r["task"], normalize(r["description"])) for r in defects}
    )
    mirrors = []
    probes = {}
    for role, regex in SYNTHESIS.items():
        totals, counts = controls(trials, role)
        group = [
            r for r in defects if re.search(regex, r["description"], re.IGNORECASE)
        ]
        asserted = {}
        for r in group:
            assert r["task"] not in asserted
            m = re.search(r"\((\d+) of (\d+) runs\)", r["description"])
            assert m
            asserted[r["task"]] = (int(m[1]), int(m[2]))
        assert asserted == counts
        probes[role] = {**totals, "matched_summary_rows": len(group)}
        mirrors.extend(group)
    independent = [r for r in defects if r not in mirrors]
    out["control_summaries_removed"] = len(mirrors)
    out["controls"] = probes
    out["screens"] = {}
    for label, pattern in SCREENS.items():
        hits = [
            r
            for r in independent
            if re.search(pattern, r["description"], re.IGNORECASE)
        ]
        out["screens"][label] = summary(hits)
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    print(json.dumps(analyze(), sort_keys=True, indent=2))
