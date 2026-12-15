"""Offline reference: each seed varies trip pairing and column order."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SOLVER = Path(__file__).with_name("reachable.py")


def solve(instance, time_limit=2.0, restarts=1, seed=734):
    with tempfile.TemporaryDirectory() as tmp:
        source, dest = Path(tmp) / "instance.json", Path(tmp) / "out.json"
        source.write_text(json.dumps(instance))
        subprocess.run([sys.executable, str(SOLVER), str(source), str(dest), "--seconds", str(time_limit),
                        "--seed", str(seed)], check=True, capture_output=True,
                       timeout=time_limit + 300)
        return json.loads(dest.read_bytes())
