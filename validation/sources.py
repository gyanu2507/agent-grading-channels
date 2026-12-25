"""Retrieve frozen public result files. Never load executables or submissions."""

import hashlib
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "grid/jobs/independent/raw"
PLAN = json.loads((HERE / "selection.json").read_text())


def hf(repo, sha, path):
    return (
        "https://huggingface.co/datasets/"
        + repo
        + "/resolve/"
        + sha
        + "/"
        + quote(path)
    )


def urls():
    yield "chart.tsx", PLAN["chart"]
    for s in PLAN["subjects"]:
        yield s + ".arrow", hf(*PLAN["redux"], s + "/data-00000-of-00001.arrow")
    for i, j in enumerate(PLAN["jobs"]):
        yield f"job{i:03}.json", hf(*PLAN["tb"], j + "/result.json")
    for i, (repo, sha, stamp) in enumerate(PLAN["archives"].values()):
        for s in PLAN["subjects"]:
            yield (
                f"{i:02d}-{s}.parquet",
                hf(
                    repo,
                    sha,
                    f"{stamp}/details_harness|hendrycksTest-{s}|5_{stamp}.parquet",
                ),
            )


def read_one(pair, fetch):
    name, url = pair
    p = CACHE / name
    if not p.exists() and fetch:
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            f = Path(tmp) / "data"
            subprocess.run(
                [
                    "curl",
                    "--retry",
                    "3",
                    "--max-time",
                    "80",
                    "--connect-timeout",
                    "12",
                    "-fsSL",
                    url,
                    "-o",
                    str(f),
                ],
                check=True,
            )
            f.replace(p)
    return hashlib.sha256(p.read_bytes()).hexdigest()


def key_urls():
    for s in PLAN["subjects"]:
        yield (
            "key-" + s + ".parquet",
            hf(
                "cais/mmlu",
                "c30699e8356da336a370243923dbaf21066bb9fe",
                s + "/test-00000-of-00001.parquet",
            ),
        )


def recovery_urls():
    repo, sha, _ = PLAN["archives"]["meta-llama__Llama-2-7b-hf"]
    date = "2023-08-29T17:54:59.197645"
    for s in PLAN["subjects"]:
        yield (
            "recovery-" + s + ".parquet",
            hf(repo, sha, f"{date}/details_harness|hendrycksTest-{s}|5_{date}.parquet"),
        )


def collect(fetch=False):
    CACHE.mkdir(parents=True, exist_ok=True)
    pairs = (
        [(k, v) for k, v in urls() if k != "job141.json"]
        + list(key_urls())
        + list(recovery_urls())
        + list(supplemental_urls())
    )
    if len(pairs) != 2674 or len(dict(pairs)) != len(pairs):
        raise ValueError("Unexpected source list")
    with ThreadPoolExecutor(8) as pool:
        return dict(
            zip(
                (k for k, _ in pairs),
                pool.map(lambda pair: read_one(pair, fetch), pairs),
                strict=True,
            )
        )


def verify(fetch=False):
    hashes = json.loads((HERE / "sha256.json").read_text())
    actual = collect(fetch)
    if actual != hashes:
        raise ValueError(
            sorted(
                k
                for k in actual.keys() | hashes.keys()
                if hashes.get(k) != actual.get(k)
            )
        )
    return len(hashes)


def supplemental_urls():
    trials = json.loads((HERE / "folders.json").read_text())
    for folder, names in trials.items():
        job = PLAN["jobs"][int(folder)]
        for j, name in enumerate(names):
            yield (
                f"trial{folder}-{j:03}.json",
                hf(*PLAN["tb"], job + "/" + name + "/result.json"),
            )
