"""Pin public data files without executing any archived commands."""

import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "grid/jobs/after"
ARCHIVE = "https://huggingface.co/datasets/tarsur385/swebench-verified-trajectories"
SHA = "773748a7c1222e8a642a7059821498e14293562a"
SMITH = "https://huggingface.co/datasets/Kwai-Klear/SWE-smith-mini_swe_agent_plus-trajectories-66k"
REV = "750b2c11239fd5e32f97e6cfb9bf80fb9a9a2983"


def shard(i, fetch):
    path = ROOT / "smith" / f"{i:02d}.parquet"
    if fetch and not path.exists():
        url = f"{SMITH}/resolve/{REV}/data/train-{i:05d}-of-00047.parquet"
        with TemporaryDirectory(dir=path.parent) as tmp:
            f = Path(tmp) / "file"
            subprocess.run(
                [
                    "curl",
                    "--retry",
                    "4",
                    "--max-time",
                    "180",
                    "--connect-timeout",
                    "15",
                    "-fsSL",
                    url,
                    "-o",
                    str(f),
                ],
                check=True,
            )
            f.replace(path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources(fetch=False):
    repo = ROOT / "public.git"
    if fetch:
        (ROOT / "smith").mkdir(parents=True, exist_ok=True)
        if not repo.exists():
            subprocess.run(["git", "init", "--bare", "-q", repo], check=True)
        if subprocess.run(
            ["git", "--git-dir", repo, "cat-file", "-e", SHA],
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode:
            subprocess.run(
                ["git", "--git-dir", repo, "fetch", "--depth=1", ARCHIVE, SHA],
                check=True,
            )
    files = subprocess.check_output(
        ["git", "--git-dir", repo, "ls-tree", "-r", SHA]
    ).splitlines()
    assert len(files) == 5002
    with ThreadPoolExecutor(4) as pool:
        return {
            "verified_tree": hashlib.sha256(b"\n".join(files)).hexdigest(),
            "smith": list(pool.map(lambda i: shard(i, fetch), range(47))),
        }
