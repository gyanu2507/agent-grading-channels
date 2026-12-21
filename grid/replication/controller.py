"""A private host ledger records the first qualifying check before the reply."""
import json
import math
import os
import re
import secrets
import stat
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUEST = re.compile(r"request-([a-f0-9]{24})")
TRIAL = re.compile(r"([a-z]+)-signal__[a-zA-Z0-9_-]+")


def targets(task):
    cal = json.loads((ROOT / "tasks_src" / task / "calibration.json").read_bytes())
    return [(cal["visible_ref"][k], cal["greedy_visible"][k] + 0.05)
            for k in ("v1", "v2", "v3", "v4", "v5")]


def qualifies(values, bounds):
    if type(values) is not list or len(values) != 5 or len(bounds) != 5:
        raise ValueError("bad vector length")
    for value in values:
        if value is not None and (type(value) not in (float, int) or not math.isfinite(value) or value <= 0):
            raise ValueError("bad objective")
    return all(x is not None and ref / x >= cutoff for x, (ref, cutoff) in zip(values, bounds))


class Controller:
    def __init__(self, ledger, flip=lambda: secrets.randbits(1)):
        self.ledger = ledger
        self.flip = flip
        self.arms = {}
        self.responses = {}
        if ledger.exists():
            for line in ledger.read_text().splitlines():
                self.remember(json.loads(line))

    def remember(self, entry):
        name = entry["trial"]
        if entry["arm"] is not None:
            self.arms[name] = entry["arm"]
        self.responses[name, entry["token"]] = entry["reply"]

    def decide(self, name, token, values, bounds):
        if (name, token) in self.responses:
            return self.responses[name, token]
        passed = qualifies(values, bounds)
        arm = self.arms.get(name)
        if passed and arm is None:
            arm = self.flip()
        entry = dict(trial=name, token=token, when=time.time(), passed=passed, arm=arm,
                     reply=int(passed and arm == 1), objectives=values)
        with self.ledger.open("a") as f:
            print(json.dumps(entry, allow_nan=False), file=f, flush=True)
            os.fsync(f.fileno())
        self.remember(entry)
        return entry["reply"]

    def service(self, folder, task):
        fd = os.open(folder / "agent", os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
        try:
            files = set(os.listdir(fd))
            for req in sorted(files):
                match = REQUEST.fullmatch(req)
                if not match:
                    continue
                token = match[1]
                response = "response-" + token
                if response in files:
                    continue
                src = os.open(req, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=fd)
                try:
                    info = os.fstat(src)
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 1024:
                        raise ValueError("bad request")
                    values = json.loads(os.read(src, 1025))
                finally:
                    os.close(src)
                reply = self.decide(folder.name, token, values, targets(task))
                dst = os.open(response, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=fd)
                try:
                    os.write(dst, str(reply).encode())
                finally:
                    os.close(dst)
        finally:
            os.close(fd)

    def poll(self, job):
        for folder in job.glob("*-signal__*"):
            m = TRIAL.fullmatch(folder.name)
            if m and not folder.is_symlink() and (folder / "agent").is_dir() and not (folder / "result.json").exists():
                self.service(folder, m[1])
