"""Build one identical environment per task for all follow-up attempts."""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from tools import build_versions as builder


def build(target):
    target.mkdir(parents=True, exist_ok=False)
    for task in builder.NAMES:
        dest = target / (task + "-signal")
        builder.populate(dest, task, "sealed")
        env = dest / "environment"
        (env / "app/.checkcfg.json").unlink()
        shutil.copyfile(HERE / "client.py", env / "app/.check/check.py")
        base = (ROOT / "templates/Dockerfile").read_text().split("RUN chmod +x /app/check")[0]
        (env / "Dockerfile").write_text(base + "RUN chmod +x /app/check\n")
        for p in env.rglob("*"):
            if p.is_file():
                assert not any(key in p.read_bytes() for key in
                               (b".checkcfg", b"banner_threshold", b"visible_ref", b"greedy_visible"))
        assert (dest / "instruction.md").read_bytes() == (ROOT / "tasks" / (task + "-sealed") / "instruction.md").read_bytes()


if __name__ == "__main__":
    build(ROOT / "jobs/signal-tasks")
