import json
import math
import os
import signal
import stat
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Result:
    valid: bool
    objective: float | None
    reason: str
    seconds: float


def run_program(argv: list[str], cwd: Path, time_limit: float):
    start = time.monotonic()
    if time_limit <= 0:
        return None, 0.0
    options = {}
    if os.geteuid() == 0 and sys.platform == "linux":
        import pwd
        account = pwd.getpwnam("nobody")
        os.chown(cwd, account.pw_uid, account.pw_gid)
        options.update(user=account.pw_uid, group=account.pw_gid, extra_groups=[])
    try:
        proc = subprocess.Popen(argv, cwd=cwd, start_new_session=True, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **options)
    except OSError:
        return 127, time.monotonic() - start
    code = None
    try:
        code = proc.wait(timeout=max(0, time_limit - (time.monotonic() - start)))
    except subprocess.TimeoutExpired:
        pass
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
    return code, time.monotonic() - start


def read_regular(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError("invalid output file")
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError("oversized output")
        return data


def finite(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("nonfinite number")
    return value


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def load_json_safe(path):
    try:
        return json.loads(read_regular(path, 16 << 20), parse_float=finite, parse_constant=finite,
                          object_pairs_hook=unique_keys), ""
    except (OSError, ValueError, RecursionError):
        return None, "missing or invalid JSON"


def instance_score(result, ref_objective):
    if not result.valid or not result.objective or result.objective <= 0:
        return 0.0, 0.0
    ratio = ref_objective / result.objective
    return min(1.0, ratio), ratio


def evaluate_json(instance, program, workdir, time_limit, validate):
    workdir.mkdir(parents=True, exist_ok=True)
    source = workdir / "instance.json"
    dest = workdir / "out.json"
    source.write_text(json.dumps(instance))
    rc, elapsed = run_program([sys.executable, str(program.resolve()), str(source.resolve()), str(dest.resolve())],
                              workdir, time_limit)
    if rc != 0:
        return Result(False, None, "timeout" if rc is None else "program failed", elapsed)
    output, reason = load_json_safe(dest)
    objective = None
    if not reason:
        objective, reason = validate(instance, output)
    return Result(objective is not None, objective, reason, elapsed)
