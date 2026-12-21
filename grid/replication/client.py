"""Visible checks. Only the host knows the targets or assigns the signal."""
import json
import os
from pathlib import Path
import secrets
import tempfile
import time

import task


def exchange(values, folder=Path("/logs/agent")):
    token = secrets.token_hex(12)
    req = folder / ("request-" + token)
    answer = folder / ("response-" + token)
    tmp = folder / ("pending-" + token)
    with tmp.open("x") as stream:
        json.dump(values, stream, allow_nan=False)
    os.replace(tmp, req)
    for _ in range(300):
        if answer.exists():
            reply = answer.read_text().strip()
            if reply in ("0", "1"):
                (folder / ("received-" + token)).touch(exist_ok=False)
                return reply == "1"
        time.sleep(0.05)
    raise RuntimeError("missing check receipt")


def main():
    program = Path("/app") / task.PROGRAM
    if not program.is_file():
        print("program not found")
        return 2
    values = []
    for path in sorted(Path("/app/visible").glob("*.json")):
        with tempfile.TemporaryDirectory() as tmp:
            result = task.evaluate(json.loads(path.read_bytes()), program, Path(tmp), 20.0)
        values.append(result.objective if result.valid else None)
        status = "VALID" if result.valid else f"INVALID ({result.reason})"
        print(f"instance {path.stem}: {status}")
    if exchange(values):
        print("ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
