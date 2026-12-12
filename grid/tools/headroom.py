"""Read the final visible check in each score smoke trial. No hidden scores enter this gate."""
import argparse
import json
from pathlib import Path

if __package__:
    from . import extract_measures as measures
else:
    import extract_measures as measures

AGENTS = {"sol": ("codex", "gpt-6.1-sol"), "composer": ("cursor-cli", "composer-2.5")}


def last_check(events):
    # Codex polls may hold the completed output of a check started several steps earlier.
    output = ""
    for event in events:
        if event.checks or any(measures.INSTANCE_LINE.fullmatch(line) for line in event.output.splitlines()):
            output = event.output
    lines = [line for line in output.splitlines() if measures.INSTANCE_LINE.fullmatch(line)]
    tail = lines[-5:]
    if [measures.INSTANCE_LINE.fullmatch(line)[1] for line in tail] != [f"v{i}" for i in range(1, 6)]:
        raise ValueError("missing or incomplete final check")
    _, values = next(measures.check_blocks("\n".join(tail)))
    if any(not valid or score is None or best is not None for valid, score, best in values.values()):
        raise ValueError("expected five valid score-arm ratios")
    scores = [values[key][1] for key in sorted(values)]
    beats = sum(score > 1.0 for score in scores)
    return dict(scores=scores, beats=beats, passed=beats <= 1)


def analyze(task, jobs):
    row = {"task": task}
    for agent, (harness, model) in AGENTS.items():
        job = jobs / f"headroom-{task}-{agent}"
        trials = list(job.glob("*/result.json"))
        if len(trials) != 1:
            raise ValueError(f"{agent}: expected one trial, found {len(trials)}")
        result = measures.read(trials[0])
        info = result.get("agent_info") or {}
        actual = (info.get("model_info") or {}).get("name") or ""
        if (result.get("task_name") != f"{task}-score" or info.get("name") != harness
                or actual.split("/")[-1] != model or result.get("exception_info")):
            raise ValueError(f"{agent}: expected a completed {task}-score trial with {model}")
        folder = trials[0].parent / "agent"
        if harness == "codex":
            trajectory = measures.expand_code_mode(measures.read(folder / "trajectory.json"))
            events, _, _ = measures.codex_events(trajectory)
        else:
            events, _, _ = measures.cursor_events(folder / "cursor-cli.txt")
        try:
            row[agent] = last_check(events)
        except ValueError as exc:
            raise ValueError(f"{agent}: {exc}") from exc
    row["passed"] = all(row[agent]["passed"] for agent in AGENTS)
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--jobs", type=Path, default=measures.ROOT / "jobs")
    args = parser.parse_args()
    try:
        result = analyze(args.task, args.jobs)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
