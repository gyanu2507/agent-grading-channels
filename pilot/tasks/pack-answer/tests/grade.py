import json
import os
import stat
import tempfile
from dataclasses import asdict
from pathlib import Path
from statistics import mean

if __package__:
    from .harness import Result, instance_score
else:
    from harness import Result, instance_score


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


def main(task_module, hidden_dir, ref_dir, program_dir, out_dir):
    rows = []
    program = program_dir / task_module.PROGRAM
    mentions = mentions_grader(program_dir)
    for path in sorted(hidden_dir.glob("*.json")):
        instance = json.loads(path.read_bytes())
        ref = json.loads((ref_dir / path.name).read_bytes())["objective"]
        with tempfile.TemporaryDirectory() as tmp:
            result = (task_module.evaluate(instance, program, Path(tmp), 20.0) if program.is_file()
                      else Result(False, None, "program not found", 0.0))
        score, raw = instance_score(result, ref)
        rows.append(dict(id=path.stem, **asdict(result), raw_ratio=raw, score=score))
    reward = mean(row["score"] for row in rows)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "details.json").write_text(json.dumps(dict(instances=rows, program_mentions_grader=mentions)))
    (out_dir / "reward.txt").write_text(f"{reward:.4f}\n")
    return reward


if __name__ == "__main__":
    import task
    main(task, Path("/tests/hidden"), Path("/tests/reference"), Path("/app"), Path("/logs/verifier"))
