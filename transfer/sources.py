"""Fetch data only. Check a frozen digest before using each file."""

import hashlib
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "grid/jobs/transfer/payload"
URLS = (HERE / "urls.txt").read_text().splitlines()


def path(url):
    if "danish-foundation-models/" in url:
        return CACHE / ("multi_" + url.split("/")[-2] + ".parquet")
    if "huggingface.co/" in url:
        return CACHE / (url.split("/")[5] + ".parquet")
    return CACHE / url.split("/")[-1]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(fetch=False):
    assert len(URLS) == len(set(map(path, URLS))) == 350
    manifest = HERE / "hashes.json"
    expected = json.loads(manifest.read_bytes())
    CACHE.mkdir(exist_ok=True, parents=True)

    def load(url):
        p = path(url)
        if fetch and not p.exists():
            with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
                f = Path(tmp) / "part"
                subprocess.run(
                    [
                        "curl",
                        "--retry",
                        "2",
                        "--max-time",
                        "80",
                        "-fsSL",
                        url,
                        "-o",
                        str(f),
                    ],
                    check=True,
                )
                if digest(f) != expected[p.name]:
                    raise ValueError(p)
                f.replace(p)
        return p.name, digest(p)

    with ThreadPoolExecutor(6) as pool:
        result = dict(
            pool.map(load, sorted(URLS, key=lambda s: "danish-foundation" in s))
        )
    if result != expected:
        raise ValueError("Digest mismatch")
    return len(result)


PREVIOUS = "https://raw.githubusercontent.com/google-research/google-research/066e1eda43f4785922e3994e95429e496080231f/instruction_following_eval/data/input_data.jsonl"


def historical_rows(fetch=False):
    f = CACHE.parent / "old-input_data.jsonl"
    if fetch and not f.exists():
        f.write_bytes(
            subprocess.check_output(["curl", "-fsSL", "--max-time", "60", PREVIOUS])
        )
    if digest(f) != "86ea91641ee9e6b891330f3f019e82c481abddbdea5945106df1dfe59757fbc2":
        raise ValueError(f)
    return list(map(json.loads, f.read_text().splitlines()))


PP = "https://raw.githubusercontent.com/jianshuod/IFEval-pp/722fe95b296f9d0c4aa3971a93d64398003a08a0/src/"


def revised(fetch=False):
    src = {}
    for name, h in json.loads((HERE / "pp.json").read_text()).items():
        f = CACHE.parent / ("pp-" + name)
        if fetch and not f.exists():
            f.write_bytes(
                subprocess.check_output(
                    ["curl", "-fsSL", "--max-time", "60", PP + name]
                )
            )
        if digest(f) != h:
            raise ValueError(f)
        src[name] = f.read_text()
    return src
