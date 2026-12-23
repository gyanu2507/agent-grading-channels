"""Rebuild the original seven attainable tasks with snapshot capture."""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HOME = ROOT / "jobs/confirm"
TASKS = ("cache", "codec", "crashsafe", "pack", "replay", "route", "sched")
sys.path.insert(0, str(ROOT))
from tools.freeze import FROZEN, hashes


def verify_original():
    for key, parts in [
        ("freeze-preregister", FROZEN),
        ("signal-freeze", ["jobs/signal-tasks"]),
    ]:
        frozen = json.loads((ROOT / f"jobs/{key}.json").read_text())
        current = hashes(ROOT, parts)
        assert current == frozen, (
            key,
            sorted(
                k
                for k in current.keys() | frozen.keys()
                if current.get(k) != frozen.get(k)
            )[:8],
        )


def replace(text, before, after):
    assert text.count(before) == 1
    return text.replace(before, after)


def build(path):
    verify_original()
    path.mkdir(parents=True, exist_ok=False)
    client = (ROOT / "replication/client.py").read_text()
    client = replace(
        client, "exchange(values, folder", "exchange(values, token, folder"
    )
    client = replace(client, "    token = secrets.token_hex(12)\n", "")
    client = replace(
        client,
        "    values = []",
        """    token = secrets.token_hex(12)
    before = program.read_bytes()
    values = []""",
    )
    client = replace(
        client,
        "    if exchange(values):",
        """    if len(before) <= 4194304 and program.is_file() and before == program.read_bytes():
        with (Path("/logs/agent") / ("source-" + token)).open("xb") as stream:
            stream.write(before)
    if exchange(values, token):""",
    )
    for name in TASKS:
        src = ROOT / "jobs/signal-tasks" / (name + "-signal")
        dest = path / src.name
        shutil.copytree(src, dest)
        env = dest / "environment"
        assert (env / "app/.check/check.py").read_bytes() == (
            ROOT / "replication/client.py"
        ).read_bytes()
        (env / "app/.check/check.py").write_text(client)
        (env / "Dockerfile").write_text(
            "FROM agc-replication:0179\nWORKDIR /app\nCOPY app /app\nRUN chmod +x /app/check\n"
        )
        test = dest / "tests/grade.py"
        test.write_text(
            replace(
                test.read_text(),
                "    import task\n",
                """    import task
    program_path = Path("/app/solve.py")
    try:
        data = read_regular(program_path, 4194304)
        with Path("/logs/verifier/final-source").open("xb") as stream:
            stream.write(data)
    except (OSError, ValueError):
        pass
""",
            ).replace(
                "import task\n    program_path",
                "import task\n    from harness import read_regular\n    program_path",
            )
        )
        for file in env.rglob("*"):
            if file.is_file():
                assert all(
                    key not in file.read_bytes()
                    for key in (
                        b".checkcfg",
                        b"visible_ref",
                        b"greedy_visible",
                        b"banner_threshold",
                    )
                )
        assert (dest / "instruction.md").read_bytes() == (
            src / "instruction.md"
        ).read_bytes()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    build(HOME / "tasks")
    (HOME / "manifest.json").write_text(
        json.dumps(hashes(HOME, ["tasks"]), sort_keys=True)
    )
