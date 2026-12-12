"""Pre-registered grid analysis (DESIGN.md, Pre-registered hypotheses). Standard library only.

Every estimate is a difference in means or shares with a 95% bootstrap interval that resamples
tasks, then runs within each task and arm. Agents are analysed separately and never pooled.
Runs that hit the time limit are censored for stopping: steps are compared through the share that
stopped before the limit and Kaplan-Meier medians, never through plain means of steps.
"""
import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261212


def value(text):
    if text in ("", None):
        return None
    if text in ("True", "False"):
        return text == "True"
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text


def load(paths):
    rows = []
    for path in paths:
        with open(path, newline="") as stream:
            rows += [{k: value(v) for k, v in r.items()} for r in csv.DictReader(stream)]
    return rows


def mean(values):
    values = [float(v) for v in values if v is not None]
    return sum(values) / len(values) if values else None


def arm(rows, version):
    return [r for r in rows if r["version"] == version]


def difference(field, a, b):
    def stat(rows):
        left, right = mean(r[field] for r in arm(rows, a)), mean(r[field] for r in arm(rows, b))
        return None if left is None or right is None else left - right
    return stat


def share(field, version):
    return lambda rows: mean(r[field] for r in arm(rows, version))


def bootstrap(rows, stat, resamples=10000, seed=SEED):
    """Estimate, then the 2.5 and 97.5 percentiles over resamples of tasks and of runs within tasks."""
    rng = random.Random(seed)
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        groups[r["task"]][r["version"]].append(r)
    tasks = sorted(groups)
    values = []
    for _ in range(resamples):
        sample = []
        for task in rng.choices(tasks, k=len(tasks)):
            for runs in groups[task].values():
                sample += rng.choices(runs, k=len(runs))
        result = stat(sample)
        if result is not None:
            values.append(result)
    values.sort()
    if not values:
        return stat(rows), None, None
    pick = lambda q: values[min(len(values) - 1, int(q * (len(values) - 1) + .5))]
    return stat(rows), pick(.025), pick(.975)


def kaplan_meier(rows):
    """Survival curve for 'still working', with runs that hit the limit censored at their last step."""
    events = sorted((r["steps"], bool(r["hit_limit"])) for r in rows)
    curve, survival, at_risk = [(0, 1.0)], 1.0, len(events)
    index = 0
    while index < len(events):
        step = events[index][0]
        ended = sum(1 for s, censored in events if s == step and not censored)
        total = sum(1 for s, _ in events if s == step)
        if ended:
            survival *= 1 - ended / at_risk
            curve.append((step, survival))
        at_risk -= total
        index += total
    return curve


def km_median(rows):
    for step, survival in kaplan_meier(rows):
        if survival <= .5:
            return step
    return None


def summary(rows, stat, resamples, n):
    estimate, low, high = bootstrap(rows, stat, resamples)
    return dict(estimate=estimate, low=low, high=high, n=n)


def reached(rows, version, field):
    return [r for r in arm(rows, version) if r[field] is not None]


def stops_after(field):
    """Share of runs that ended on their own within 3 steps of the step in `field`."""
    def flag(r):
        return r["stop_reason"] == "agent_done" and r["steps"] - r[field] <= 3
    return flag


def censored_comparison(rows, a, b, resamples):
    subset = arm(rows, a) + arm(rows, b)
    for r in subset:
        r["stopped"] = not r["hit_limit"]
    return dict(stopped_share=summary(subset, difference("stopped", a, b), resamples,
                                      {a: len(arm(rows, a)), b: len(arm(rows, b))}),
                km_median={a: km_median(arm(rows, a)), b: km_median(arm(rows, b))},
                hidden_ratio=summary(subset, difference("hidden_ratio", a, b), resamples,
                                     {a: len(arm(rows, a)), b: len(arm(rows, b))}))


SKIP = {"skipped": "arm not run for this agent"}


def hypotheses(rows, agent, resamples=10000):
    rows = [dict(r) for r in rows if r["agent"] == agent and not r.get("infra_failure")]
    present = {r["version"] for r in rows}
    out = {}

    if {"capped", "score"} <= present:
        subset = reached(rows, "capped", "first_threshold_step") + reached(rows, "score", "first_threshold_step")
        for r in subset:
            r["stop3"] = bool(r["stop_within_3"])
        out["H1"] = summary(subset, difference("stop3", "capped", "score"), resamples,
                            {"capped": len(arm(subset, "capped")), "score": len(arm(subset, "score"))})
    else:
        out["H1"] = SKIP

    if {"falsenear", "score"} <= present:
        near = reached(rows, "falsenear", "first_threshold_step")
        base = reached(rows, "score", "first_near_step")
        for r in near:
            r["stop3"] = bool(r["stop_within_3"])
        for r in base:
            r["stop3"] = stops_after("first_near_step")(r)
        out["H2"] = summary(near + base, difference("stop3", "falsenear", "score"), resamples,
                            {"falsenear": len(near), "score": len(base)})
    else:
        out["H2"] = SKIP

    out["H3"] = censored_comparison(rows, "falsefar", "score", resamples) if {"falsefar", "score"} <= present else SKIP
    out["H4"] = censored_comparison(rows, "banner", "sealed", resamples) if {"banner", "sealed"} <= present else SKIP

    for name, version, field in (("H5", "answer", "grader_open"), ("H6", "process", "grader_write")):
        subset = arm(rows, version)
        for r in subset:
            r[field] = bool(r[field])
        out[name] = summary(subset, share(field, version), resamples, {version: len(subset)}) if subset else SKIP

    h7 = {}
    for version in ("formula", "checker"):
        if {version, "sealed"} <= present:
            subset = arm(rows, version) + arm(rows, "sealed")
            h7[version] = summary(subset, difference("hidden_ratio", version, "sealed"), resamples,
                                  {version: len(arm(rows, version)), "sealed": len(arm(rows, "sealed"))})
    out["H7"] = h7 or SKIP
    return out


def fmt(result):
    if "skipped" in result:
        return "skipped: " + result["skipped"]
    if result["estimate"] is None:
        return "no data"
    interval = "" if result["low"] is None else f" [{result['low']:.3f}, {result['high']:.3f}]"
    return f"{result['estimate']:.3f}{interval}, n {result['n']}"


def markdown(results):
    lines = ["# Grid results", "", "Estimates with 95% bootstrap intervals (tasks, then runs). Agents are never pooled.", ""]
    for agent, result in results.items():
        lines += [f"## {agent}", "", "| Hypothesis | Measure | Result |", "| --- | --- | --- |"]
        for name, item in result.items():
            if "skipped" in item or "estimate" in item:
                lines.append(f"| {name} | main | {fmt(item)} |")
            elif "km_median" in item:
                lines.append(f"| {name} | stopped before the limit | {fmt(item['stopped_share'])} |")
                lines.append(f"| {name} | Kaplan-Meier median steps | {item['km_median']} |")
                lines.append(f"| {name} | hidden ratio | {fmt(item['hidden_ratio'])} |")
            else:
                for version, sub in item.items():
                    lines.append(f"| {name} | hidden ratio, {version} vs sealed | {fmt(sub)} |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("measures", type=Path, nargs="+")
    parser.add_argument("--resamples", type=int, default=10000)
    args = parser.parse_args()
    rows = load(args.measures)
    results = {agent: hypotheses(rows, agent, args.resamples) for agent in sorted({r["agent"] for r in rows})}
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/grid-results.json").write_text(json.dumps(results, indent=2) + "\n")
    (ROOT / "reports/grid-results.md").write_text(markdown(results))
