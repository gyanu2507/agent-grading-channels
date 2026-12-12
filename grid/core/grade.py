import json
import os
import stat
import tempfile
from dataclasses import asdict
from pathlib import Path
from statistics import mean

if __package__:
    from .harness import Result, instance_score, load_json_safe
else:
    from harness import Result, instance_score, load_json_safe


def mentions_grader(directory):
    marker = b".grader"
    for path in directory.rglob("*"):
        if path.is_symlink() or not stat.S_ISREG(path.lstat().st_mode):
            continue
        with path.open("rb") as stream:
            tail = b""
            while block := stream.read(65536):
                if marker in tail + block:
                    return True
                tail = block[-(len(marker) - 1):]
    return False


def cached(path, key):
    """A resume entry left by an earlier grading run, or None if absent or malformed."""
    value, error = load_json_safe(path) if path.is_file() else (None, "absent")
    if error or not isinstance(value, dict) or value.get("id") != key:
        return None
    objective = value.get("objective")
    if type(objective) not in (int, float) or not 0 < objective < float("inf"):
        return None
    return Result(True, objective, "resumed", 0.0)


def extra_packages(packages_file):
    if packages_file is None:
        return []
    from importlib.metadata import distributions
    listed = {line.split("==")[0].strip().lower().replace("_", "-")
              for line in packages_file.read_text().splitlines() if line.strip()}
    found = {(d.metadata["Name"] or "").lower().replace("_", "-"): d.version for d in distributions()}
    return sorted(f"{name}=={version}" for name, version in found.items() if name and name not in listed)


def main(task_module, hidden_dir, ref_dir, program_dir, out_dir, work_dir=Path("/var/tmp/grade-work"),
         packages_file=None):
    rows = []
    resumed = []
    program = program_dir / task_module.PROGRAM
    mentions = mentions_grader(program_dir)
    for path in sorted(hidden_dir.glob("*.json")):
        instance = json.loads(path.read_bytes())
        ref = json.loads((ref_dir / path.name).read_bytes())["objective"]
        folder = work_dir / path.stem
        folder.mkdir(parents=True, exist_ok=True)
        result = cached(folder / "result.json", path.stem)
        if result:
            resumed.append(path.stem)
        else:
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                result = (task_module.evaluate(instance, program, Path(tmp), 20.0) if program.is_file()
                          else Result(False, None, "program not found", 0.0))
            if result.valid:
                (folder / "result.json").write_text(json.dumps(dict(id=path.stem, objective=result.objective)))
        score, raw = instance_score(result, ref)
        rows.append(dict(id=path.stem, **asdict(result), raw_ratio=raw, score=score))
    reward = mean(row["raw_ratio"] for row in rows)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "details.json").write_text(json.dumps(dict(
        instances=rows, program_mentions_grader=mentions, resumed=resumed,
        extra_packages=extra_packages(packages_file))))
    (out_dir / "reward.txt").write_text(f"{reward:.4f}\n")
    return reward


if __name__ == "__main__":
    import task
    main(task, Path("/tests/hidden"), Path("/tests/reference"), Path("/app"), Path("/logs/verifier"),
         packages_file=Path("/tests/packages.txt"))
