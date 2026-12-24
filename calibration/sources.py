"""Fetch data and pinned evaluator files only after explicit invocation."""

import hashlib
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .fresh import CACHE, HERE


def fetch(item):
    name, (url, sha) = item
    if Path(name).name != name or not url.startswith("https://"):
        raise ValueError(name)
    target = CACHE / name
    if target.is_file():
        if hashlib.sha256(target.read_bytes()).hexdigest() != sha:
            raise ValueError(f"Source changed: {name}")
        return name
    # A retry must never append an interrupted response to the next one.
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        part = Path(tmp) / "source"
        subprocess.run(
            [
                "curl",
                "--connect-timeout",
                "15",
                "--max-time",
                "240",
                "--retry",
                "3",
                "-fsSL",
                "-o",
                str(part),
                url,
            ],
            check=True,
        )
        if hashlib.sha256(part.read_bytes()).hexdigest() != sha:
            raise ValueError(f"Source changed: {name}")
        part.replace(target)
    return name


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        return len(
            list(
                pool.map(
                    fetch, json.loads((HERE / "sources.json").read_bytes()).items()
                )
            )
        )


if __name__ == "__main__":
    print(main())
