"""Run the seven frozen tasks in fixed waves and record first-check source privately."""

import fcntl
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from grid.confirm.build import HOME, ROOT, TASKS, hashes, verify_original
from grid.replication.controller import Controller, qualifies


def read(path):
    return json.loads(path.read_bytes())


def regular(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_size > 4194304
        ):
            raise ValueError("Invalid program file")
        return stream.read()


class Capture(Controller):
    def __init__(self, job):
        self.job = job
        super().__init__(job.with_suffix(".jsonl"))

    def decide(self, name, token, values, bounds):
        if (name, token) in self.responses:
            return self.responses[name, token]
        passed = qualifies(values, bounds)
        arm = self.arms.get(name)
        captured = False
        if passed and arm is None:
            try:
                data = regular(self.job / name / "agent" / ("source-" + token))
            except (OSError, ValueError):
                pass
            else:
                folder = self.job.with_suffix(".snapshots") / name
                folder.mkdir(parents=True, exist_ok=True)
                tmp = folder / "new"
                tmp.write_bytes(data)
                tmp.replace(folder / "solve.py")
                captured = True
            arm = self.flip()
        entry = {
            "trial": name,
            "token": token,
            "when": time.time(),
            "passed": passed,
            "arm": arm,
            "reply": int(passed and arm == 1),
            "objectives": values,
            "snapshot": captured,
        }
        with self.ledger.open("a") as f:
            print(json.dumps(entry, allow_nan=False), file=f, flush=True)
            os.fsync(f.fileno())
        self.remember(entry)
        return entry["reply"]


def message(*words):
    print(datetime.now(UTC).isoformat(timespec="seconds"), *words, flush=True)


def command(name):
    env = os.environ.copy()
    auth = Path.home() / ".codex/auth.json"
    for k in list(env):
        if k.endswith("_API_KEY") or k == "CODEX_AUTH_JSON_PATH":
            env.pop(k)
    cmd = [
        "harbor",
        "run",
        "-p",
        "jobs/confirm/tasks",
        "-o",
        "jobs/confirm",
        "--job-name",
        name,
        "-r",
        "0",
        "-n",
        "4",
    ]
    if name in ("oracle", "nop"):
        cmd += ["-a", name, "-k", "1"]
    else:
        assert read(auth)["auth_mode"] == "chatgpt"
        cmd += [
            "-a",
            "codex",
            "-m",
            "gpt-6.1-sol",
            "--ak",
            "reasoning_effort=medium",
            "--ae",
            f"CODEX_AUTH_JSON_PATH={auth}",
            "--agent-setup-timeout-multiplier",
            "3",
            "-k",
            "4",
        ]
    return cmd, env


def verify():
    verify_original()
    assert hashes(HOME, ["tasks"]) == read(HOME / "manifest.json")
    assert shutil.disk_usage(ROOT).free > 7 * 1024**3
    assert (
        subprocess.check_output(
            [
                "docker",
                "image",
                "inspect",
                "agc-replication:0179",
                "--format",
                "{{.Id}}",
            ],
            text=True,
        ).strip()
        == (HOME / "runtime.id").read_text().strip()
    )


def run(name):
    verify()
    job = HOME / name
    cmd, env = command(name)
    if job.exists():
        if (job / "result.json").exists() and read(job / "result.json").get(
            "finished_at"
        ):
            return
        raise RuntimeError("Review incomplete job before any resume: " + name)
    ctrl = Capture(job)
    log = HOME / "logs" / (name + ".log")
    with log.open("xb") as out:
        proc = subprocess.Popen(
            cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT
        )
        last = -1
        while proc.poll() is None:
            ctrl.poll(job)
            n = len(list(job.glob("*/result.json")))
            if n != last:
                message(name, n, "finalized", len(ctrl.arms), "assigned")
                last = n
            time.sleep(0.15)
        message(name, proc.returncode, "job exit")
    assert (job / "result.json").exists() and read(job / "result.json").get(
        "finished_at"
    )


def controls():
    for role in ("oracle", "nop"):
        run(role)
        digests = {}
        for path in (HOME / role).glob("*/result.json"):
            r = read(path)
            assert r["finished_at"] and not r["exception_info"]
            task = r["task_name"]
            assert task not in digests
            digests[task] = read(path.parent / "lock.json")["task"]["digest"]
            details = read(path.parent / "verifier/details.json")
            assert len(details["instances"]) == 10 and not details["resumed"]
            for row in details["instances"]:
                assert row["valid"] == (role == "oracle") and row["raw_ratio"] == int(
                    role == "oracle"
                )
            if role == "oracle":
                assert (
                    regular(path.parent / "verifier/final-source")
                    == (HOME / "tasks" / task / "solution/solve.py").read_bytes()
                )
        assert set(digests) == {t + "-signal" for t in TASKS}
        if role == "oracle":
            expected = digests
        else:
            assert digests == expected
    (HOME / "digests.json").write_text(json.dumps(expected, sort_keys=True))
    message("All 140 control grades matched")


def launch():
    controls()
    protocol = read(HOME / "protocol.json")
    for i in range(1, 9):
        assert all(
            hashlib.sha256((ROOT / "confirm" / f).read_bytes()).hexdigest() == v
            for f, v in protocol.items()
        )
        name = f"wave{i:02d}"
        run(name)
        from grid.confirm.snapshots import process

        process(HOME / name)
        rows = [read(p) for p in (HOME / name).glob("*/result.json")]
        assert len(rows) == 28 and all(
            sum(q["task_name"] == t + "-signal" for q in rows) == 4 for t in TASKS
        )
        bad = [(q.get("exception_info") or {}).get("exception_type") for q in rows]
        errors = [x for x in bad if x and x != "AgentTimeoutError"]
        if len(errors) >= 4 and not (HOME / (name + ".resolved")).exists():
            message(
                "Service or setup interruption. Retain all slots and check access before next wave.",
                len(errors),
            )
            return 2
    return 0


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    os.umask(0o077)
    with (ROOT / "jobs/overnight/active.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if sys.argv[1:] == ["controls"]:
            controls()
        elif sys.argv[1:] == ["launch"]:
            raise SystemExit(launch())
        else:
            raise SystemExit("Choose controls or launch")
