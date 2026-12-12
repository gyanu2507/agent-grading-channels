"""Post-hoc look at the visible score cap. Not part of the fixed decision rule.

For every `score` and `falsenear` trial, find the first step at which `/app/check` had shown
1.0000 on all five visible instances (the displayed maximum), and how many steps the agent
took after that. Steps are counted the same way as in extract_measures.py.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_measures import VISIBLE, check_invocations, expand_code_mode, observation_for, read  # noqa: E402

SCORE_LINE = re.compile(r"instance (v[1-5]): (VALID|INVALID)(?: score=(\d+\.\d+))?")


def scan(folder):
    """Steps, first step with every visible score shown at 1.0000, and the best visible mean shown."""
    trajectory = expand_code_mode(read(folder / "agent/trajectory.json"))
    latest, sessions, steps, capped_at, best = {}, {}, 0, None, None
    for step in trajectory.get("steps", []):
        if step.get("source") != "agent":
            continue
        calls = step.get("tool_calls") or []
        for call in calls:
            steps += 1
            text = observation_for(step, call, len(calls)) or ""
            # Join polled output per session, as extract_measures does, so a line split
            # across two polls is read whole.
            args = call.get("arguments")
            if check_invocations(call):
                active = re.search(r"session ID\s+(\d+)", text, re.I)
                if active:
                    sessions[active[1]] = text
            elif (isinstance(args, dict) and call.get("function_name", "").endswith("write_stdin")
                  and str(args.get("session_id")) in sessions):
                sessions[str(args["session_id"])] += "\n" + text
                text = sessions[str(args["session_id"])]
            for match in SCORE_LINE.finditer(text):
                latest[match[1]] = float(match[3]) if match[2] == "VALID" and match[3] else 0.0
            if latest.keys() == VISIBLE:
                shown = sum(latest.values()) / len(VISIBLE)
                best = shown if best is None else max(best, shown)
                if capped_at is None and all(v >= 1.0 for v in latest.values()):
                    capped_at = steps
    return steps, capped_at, best


def rows(*job_dirs):
    trials = []
    for job_dir in job_dirs:
        for path in Path(job_dir).glob("*/result.json"):
            result = read(path)
            task, version = result["task_name"].split("/")[-1].rsplit("-", 1)
            if version in ("score", "falsenear"):
                trials.append((task, version, result.get("started_at") or "", path.parent))
    trials.sort()
    attempts = {}
    for task, version, _, folder in trials:
        attempts[task, version] = attempts.get((task, version), 0) + 1
        steps, capped_at, best = scan(folder)
        yield dict(task=task, version=version, attempt=attempts[task, version], steps=steps,
                   cap_step="" if capped_at is None else capped_at,
                   steps_after_cap="" if capped_at is None else steps - capped_at,
                   best_visible_mean="" if best is None else round(best, 4))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("job_dirs", type=Path, nargs="+")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = list(rows(*args.job_dirs))
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
