"""Retrieve pinned public data files only. Check every cached file on reuse."""

import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "grid/jobs/offline24"
SWE = "40f164d5b8f1d249bf95a6df8b74b577fd8e519d"
PLUS = "87418456d3a8c2bc6265f24ff91d2dd0e7993f4b"
TREE = f"https://api.github.com/repos/SWE-bench/experiments/git/trees/{SWE}?recursive=1"
MED = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/"


def urls(tree):
    assert not tree["truncated"] and tree["sha"] == SWE
    entries = {
        "eval.json": f"https://raw.githubusercontent.com/evalplus/evalplus.github.io/{PLUS}/results.json"
    }
    for row in tree["tree"]:
        parts = row["path"].split("/")
        if (
            len(parts) == 5
            and parts[0] == "evaluation"
            and parts[1] in {"lite", "verified"}
            and parts[3:] == ["results", "results.json"]
        ):
            entries[f"{parts[1]}-{parts[2]}.json"] = (
                f"https://raw.githubusercontent.com/SWE-bench/experiments/{SWE}/"
                + row["path"]
            )
    assert len(entries) == 220
    for suffix in ["opt", *range(1, 41)]:
        name = f"pmed{suffix}.txt"
        entries[name] = MED + name
    return entries


def fetch(item):
    name, url = item
    assert Path(name).name == name
    f = CACHE / name
    if not f.exists():
        data = subprocess.check_output(
            ["curl", "--retry", "2", "--max-time", "30", "-fsSL", url]
        )
        if f.suffix == ".json":
            json.loads(data)
        f.write_bytes(data)
    return name, hashlib.sha256(f.read_bytes()).hexdigest()


def verify(name):
    f = CACHE / name
    expected = json.loads((HERE / "hashes.json").read_bytes())[name]
    assert hashlib.sha256(f.read_bytes()).hexdigest() == expected
    return f


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    fetch(("experiments.tree", TREE))
    entries = urls(json.loads((CACHE / "experiments.tree").read_bytes()))
    with ThreadPoolExecutor(5) as pool:
        hashes = dict(pool.map(fetch, entries.items()))
    return hashes


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, indent=2))
