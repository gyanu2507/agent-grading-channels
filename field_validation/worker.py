"""Run inside a disposable network-disabled container with no mounted host paths."""

import json
import os
import subprocess
import sys

PROGRAM = r"""
import json
import sys
parts = json.load(sys.stdin)
namespace = {"__name__": "__main__"}
for index, text in enumerate(parts):
    try:
        exec(compile(text, "<part>", "exec"),namespace)
    except BaseException as error:
        print("STATUS", index, type(error).__name__,file=sys.stderr)
        sys.exit(1)
print("STATUS pass",file=sys.stderr)
"""


def run(parts, seed):
    try:
        result = subprocess.run(
            [sys.executable, "-S", "-B", "-c", PROGRAM],
            env={**os.environ, "PYTHONHASHSEED": str(seed)},
            input=json.dumps(parts).encode(),
            timeout=TIMEOUT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return "timeout"
    last = result.stderr.splitlines()[-1:] or [b""]
    fields = last[0].decode("utf8", "replace").split()
    if result.returncode == 0 and fields == ["STATUS", "pass"]:
        return "pass"
    if len(fields) != 3 or fields[0] != "STATUS":
        raise RuntimeError(f"Worker failed with code {result.returncode}")
    _, index, name = fields
    step = ["solution", "setup", "test"][min(2, int(index))]
    return step + "." + name


if __name__ == "__main__":
    TIMEOUT = 30 if sys.argv[1:] == ["30"] else 5
    print(json.dumps({"python": sys.version.split()[0]}), flush=True)
    for line in sys.stdin:
        row = json.loads(line)
        parts = [row["solution"], row["setup"]]
        tests = row["tests"]
        batch = run([*parts, *tests], row["seed"])
        single = [run([*parts, case], row["seed"]) for case in tests]
        print(
            json.dumps(
                {
                    "release": row["release"],
                    "task": row["task"],
                    "seed": row["seed"],
                    "batch": batch,
                    "single": single,
                }
            ),
            flush=True,
        )
