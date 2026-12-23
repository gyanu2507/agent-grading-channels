"""Check the installed CLI via session metadata if Harbor recorded its startup warning."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from grid.confirm import analysis as a

WARNING = (
    "WARNING: failed to clean up stale arg0 temp dirs: Cross-device link (os error 18)"
)
VERSION = "0.179.0"


def verified(path, record):
    info = record.get("agent_info") or {}
    if info.get("version") != WARNING:
        return record
    evidence = []
    for session in (path.parent / "agent/sessions").rglob("*.jsonl"):
        with session.open() as f:
            meta = json.loads(f.readline())
        a.require(meta["type"] == "session_meta", "Missing session header")
        evidence.append(meta["payload"]["cli_version"])
    trace = path.parent / "agent/trajectory.json"
    if trace.is_file():
        version = a.read(trace).get("agent", {}).get("version")
        if version:
            evidence.append(version)
    a.require(
        evidence and set(evidence) == {VERSION}, "Missing or conflicting client version"
    )
    return {**record, "agent_info": {**info, "version": VERSION}}


def release(base, output):
    read = a.read

    def checked(path):
        record = read(path)
        return verified(path, record) if path.name == "result.json" else record

    with patch.object(a, "read", checked):
        return a.export(base, output)


if __name__ == "__main__":
    assert __debug__
    print(release(a.HOME, a.HERE), end="")
