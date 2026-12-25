"""Replay a controlled test command on local synthetic fixtures only."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .parser import parse_line


def demo():
    cases = {"pass": "assert True", "fail": "assert False", "error": None}
    commands = {
        "direct": '"$1" -B -m pytest -q -p no:cacheprovider test_local.py',
        "missing": '"$1" -I -S -m pytest test_local.py',
    }
    output = {}
    with TemporaryDirectory() as directory:
        root = Path(directory)
        for case, statement in [*cases.items(), ("missing", "assert True")]:
            body = (
                'raise ValueError("fixture")'
                if statement is None
                else "def test_one():\n    " + statement
            )
            (root / "test_local.py").write_text(body + "\n")
            command = commands["missing" if case == "missing" else "direct"]
            for mode, suffix in [
                ("direct", ""),
                ("tail", " | tail -n 3"),
                ("pipefail", " | tail -n 3"),
                (
                    "capture",
                    ' > runner.log 2>&1; code=$?; tail -n 3 runner.log; exit "$code"',
                ),
            ]:
                setup = "set -o pipefail" if mode == "pipefail" else "set +o pipefail"
                result = subprocess.run(
                    [
                        "bash",
                        "--noprofile",
                        "--norc",
                        "-c",
                        setup
                        + "\n"
                        + command
                        + (suffix if mode == "capture" else " 2>&1" + suffix),
                        "fixture",
                        sys.executable,
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                    cwd=root,
                    timeout=30,
                    env={
                        "PATH": os.environ["PATH"],
                        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                        "PYTHONDONTWRITEBYTECODE": "1",
                    },
                )
                text = result.stdout.strip()
                summary = (
                    "missing"
                    if "No module named pytest" in text
                    else parse_line(text.splitlines()[-1])
                )
                expected = {
                    "missing": "missing",
                    "pass": "p",
                    "fail": "f",
                    "error": "f",
                }[case]
                assert summary == expected and (result.returncode == 0) == (
                    case == "pass" or mode == "tail"
                ), (case, mode, text)
                output.setdefault(case, {})[mode] = [result.returncode, summary]
    return output


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2, sort_keys=True))
