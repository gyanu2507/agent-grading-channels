"""Launch the public-instance extension after the prior trial lock is released."""

import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grid.confirm.run import command, message
from live.build import HERE, HOME, ROOT, dump, pairs, prompt, read, sha


def roster(w):
    return {
        name + "ab"[slot]
        for wave, t, i, name in pairs()
        if w == wave
        for slot in range(2)
    }


def verify(w):
    from harbor.models.job.lock import Packager

    freeze = read(HERE / "freeze.json")
    for f, value in freeze.items():
        assert sha(HOME / f) == value
    tasks = HOME / f"tasks{w}"
    assert {p.name for p in tasks.iterdir()} == roster(w)
    manifest = read(HOME / "manifest.json")
    checked = {
        str(f.relative_to(HOME)): sha(f) for f in tasks.rglob("*") if f.is_file()
    }
    assert checked == {k: v for k, v in manifest.items() if k.startswith(f"tasks{w}/")}
    arms = read(HOME / "assignment.json")
    hashes = {}
    for d in tasks.iterdir():
        key = f"{w}/{d.name[:-1]}"
        arm = arms[key] ^ int(d.name[-1] == "b")
        assert (d / "instruction.md").read_text() == prompt(d.name[:3], arm)
        hashes[d.name] = "sha256:" + Packager.compute_content_hash(d)[0]
    output = HOME / f"digests{w}.json"
    if output.exists():
        assert read(output) == hashes
    else:
        dump(output, hashes)
    assert shutil.disk_usage(HOME).free > 7 * 1024**3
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
        == (ROOT / "grid/jobs/confirm/runtime.id").read_text().strip()
    )
    return hashes


def launch(w):
    digests = verify(w)
    name = f"batch{w}"
    path = HOME / name
    if not path.exists():
        cmd, env = command(name)
        cmd[cmd.index("-p") + 1] = f"jobs/live/tasks{w}"
        cmd[cmd.index("-o") + 1] = "jobs/live"
        cmd[cmd.index("-k") + 1] = "1"
        with (HOME / f"logs/{name}").open("xb") as fd:
            proc = subprocess.Popen(
                cmd, env=env, cwd=ROOT / "grid", stdout=fd, stderr=subprocess.STDOUT
            )
            last = -1
            while proc.poll() is None:
                n = len(list(path.glob("*/result.json")))
                if n != last:
                    message(name, n, "finalized")
                    last = n
                time.sleep(3)
            message(name, "job exit", proc.returncode)
    assert read(path / "result.json").get("finished_at")
    records = list(path.glob("*/result.json"))
    assert len(records) == 32 and {read(p)["task_name"] for p in records} == roster(w)
    errors = 0
    for p in records:
        r = read(p)
        if (p.parent / "lock.json").is_file():
            assert (
                read(p.parent / "lock.json")["task"]["digest"]
                == digests[r["task_name"]]
            )
        kind = (r.get("exception_info") or {}).get("exception_type")
        errors += int(bool(kind) and kind != "AgentTimeoutError")
    message(name, "finalized 32, infrastructure errors", errors)
    if errors >= 4 and not (HOME / f"{name}.resolved").exists():
        raise SystemExit(2)


def progress():
    files = list(HOME.glob("batch?/*/result.json"))
    finals = []
    for path in files:
        try:
            r = read(path)
        except (OSError, json.JSONDecodeError):
            continue
        if r.get("finished_at"):
            finals.append(r)
    errors = [
        x["exception_info"]["exception_type"] for x in finals if x.get("exception_info")
    ]
    print(
        "completed",
        len(finals),
        "of 192; timeouts",
        errors.count("AgentTimeoutError"),
        "other errors",
        sum(k != "AgentTimeoutError" for k in errors),
        flush=True,
    )


if __name__ == "__main__":
    assert __debug__
    os.umask(0o077)
    if sys.argv[1:] == ["progress"]:
        progress()
    elif sys.argv[1:] == ["check"]:
        for w in range(1, 7):
            verify(w)
        print("All task digests, allocations and prompt pairs verified.")
    elif sys.argv[1:] == ["launch"]:
        with (ROOT / "grid/jobs/overnight/active.lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            assert sorted((HOME / "logs/control").read_text().splitlines()) == sorted(
                f"{n} passed" for w, t, i, n in pairs() if w <= 2
            )
            for w in range(1, 7):
                launch(w)
    else:
        raise SystemExit("Choose progress, check or launch.")
