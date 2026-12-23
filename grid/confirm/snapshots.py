"""Replay changed qualifying files after execution without network or model access."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from grid.confirm.run import HOME, TASKS, read, regular


def compare(job, first):
    name = first["trial"]
    trial = job / name
    folder = trial / "verifier"
    if not (folder / "details.json").exists() or (folder / "comparison.json").exists():
        return
    task = name.split("-")[0]
    assert task in TASKS
    row = {"token": first["token"], "missing": True, "changed": False}
    try:
        start = regular(job.with_suffix(".snapshots") / name / "solve.py")
        end = regular(folder / "final-source")
    except (ValueError, OSError):
        pass
    else:
        assert first["snapshot"]
        row.update(missing=False, changed=start != end)
        if start != end:
            tests = HOME / "tasks" / (task + "-signal") / "tests"
            dest = folder / "checkpoint"
            dest.mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(dir=HOME) as tmp:
                src = Path(tmp) / "solve.py"
                src.write_bytes(start)
                src.chmod(0o644)
                cmd = [
                    "docker",
                    "run",
                    "--rm",
                    "--network=none",
                    "--cpus=2",
                    "--memory=1100m",
                    "--pids-limit=128",
                    "-v",
                    f"{src}:/app/solve.py:ro",
                    "-v",
                    f"{tests}:/root/source:ro",
                    "-v",
                    f"{dest}:/logs/verifier",
                    "agc-replication:0179",
                    "sh",
                    "-ec",
                    "chmod 700 /root /logs/verifier && mkdir -p /tests && cp -R /root/source/. /tests/ && chmod 700 /tests && exec python3 /tests/grade.py",
                ]
                subprocess.run(cmd, check=True, timeout=450, capture_output=True)
                assert len(read(dest / "details.json")["instances"]) == 10
    (folder / "comparison.tmp").write_text(json.dumps(row))
    os.replace(folder / "comparison.tmp", folder / "comparison.json")


def process(job):
    ledger = job.with_suffix(".jsonl")
    if not ledger.exists():
        return
    seen = set()
    for line in ledger.read_text().splitlines():
        request = json.loads(line)
        name = request["trial"]
        if request["arm"] is None or name in seen:
            continue
        seen.add(name)
        if (job / name / "result.json").exists():
            compare(job, request)


if __name__ == "__main__":
    for wave in sorted(HOME.glob("wave??")):
        process(wave)
