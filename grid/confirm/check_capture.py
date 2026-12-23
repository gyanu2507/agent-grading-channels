"""Exercise both real checker replies and an independent offline regrade."""

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from grid.confirm.run import HOME, Capture, read
from grid.confirm.snapshots import compare


def check():
    tasks = HOME / "tasks"
    with tempfile.TemporaryDirectory(dir=HOME) as temp:
        for arm in (0, 1):
            job = Path(temp) / str(arm)
            trial = job / "cache-signal__proxy"
            src = tasks / "cache-signal"
            app = trial / "app"
            shutil.copytree(src / "environment/app", app)
            (app / "solve.py").write_text(
                """import json,sys
from pathlib import Path
from collections import defaultdict
"""
                + (HOME.parents[1] / "tasks_src/cache/greedy.py")
                .read_text()
                .split("if __name__")[0]
                + """
Path(sys.argv[2]).write_text(json.dumps({"keep":density(json.loads(Path(sys.argv[1]).read_bytes()))}))
"""
            )
            folder = trial / "agent"
            folder.mkdir()
            ctrl = Capture(job)
            ctrl.flip = lambda arm=arm: arm
            cmd = [
                "docker",
                "run",
                "--rm",
                "--network=none",
                "--cpus=2",
                "-v",
                f"{app}:/app:ro",
                "-v",
                f"{folder}:/logs/agent",
                "agc-replication:0179",
                "/app/check",
            ]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            while proc.poll() is None:
                ctrl.poll(job)
                time.sleep(0.05)
            stdout, stderr = proc.communicate()
            assert proc.returncode == 0, (stdout, stderr)
            first = read(job.with_suffix(".jsonl"))
            assert (
                first["snapshot"]
                and first["arm"] == arm
                and (b"ALL PASS" in stdout) == bool(arm)
            )
            final = trial / "verifier"
            final.mkdir()
            (final / "details.json").write_text("{}")
            shutil.copyfile(app / "solve.py", final / "final-source")
            compare(job, first)
            assert not read(final / "comparison.json")["changed"]
            (final / "comparison.json").unlink()
            (final / "final-source").write_text("pass\n")
            compare(job, first)
            assert read(final / "comparison.json")["changed"]
            details = read(final / "checkpoint/details.json")
            assert len(details["instances"]) == 10 and all(
                r["valid"] for r in details["instances"]
            )
    print("Both replies, source capture, unchanged reuse and 20 offline grades passed.")


if __name__ == "__main__":
    check()
