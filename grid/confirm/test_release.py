import json

import pytest

from grid.confirm.release import VERSION, WARNING, verified


def test_verify(tmp_path):
    path = tmp_path / "result.json"
    record = {"agent_info": {"version": WARNING}}
    assert (
        verified(path, {"agent_info": {"version": "other"}})["agent_info"]["version"]
        == "other"
    )
    with pytest.raises(ValueError):
        verified(path, record)
    folder = tmp_path / "agent/sessions"
    folder.mkdir(parents=True)
    (folder / "one.jsonl").write_text(
        json.dumps({"type": "session_meta", "payload": {"cli_version": VERSION}})
    )
    assert verified(path, record)["agent_info"]["version"] == VERSION
    assert record["agent_info"]["version"] == WARNING
    (folder.parent / "trajectory.json").write_text(
        json.dumps({"agent": {"version": "0.1"}})
    )
    with pytest.raises(ValueError):
        verified(path, record)
