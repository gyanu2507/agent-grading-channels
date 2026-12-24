"""Check the public summaries offline, with optional pinned input replay."""

import argparse
import json
import sys
from pathlib import Path

from . import falsify, grouping, independent, native, ranks, repair

HERE = Path(__file__).resolve().parent


def load(file):
    return json.loads((HERE / file).read_text())


def check(file, data):
    if data != load(file):
        raise ValueError(file)
    print("Checked", file, flush=True)


def fetch():
    from concurrent.futures import ThreadPoolExecutor

    from calibration import sources
    from extensions import sources as swe

    want = json.loads((sources.HERE / "sources.json").read_text())
    files = [
        (key, v)
        for key, v in want.items()
        if key.startswith(("wt", "nug", "cap")) and key.endswith((".txt", ".dat"))
    ]
    sources.CACHE.mkdir(parents=True, exist_ok=True)
    swe.CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(sources.fetch, files))
        swe.fetch(("experiments.tree", swe.TREE))
        urls = swe.urls(json.loads((swe.CACHE / "experiments.tree").read_text()))
        list(
            pool.map(
                swe.fetch,
                [
                    (k, v)
                    for k, v in urls.items()
                    if k.startswith(("lite-", "verified-"))
                ],
            )
        )


def main():
    if not __debug__ or sys.version_info < (3, 12):
        raise RuntimeError("Use Python 3.12+ with assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--fetch",
        action="store_true",
        help="Download pinned files and run the source checks",
    )
    group.add_argument(
        "--cached",
        action="store_true",
        help="Include source checks from a populated cache",
    )
    args = parser.parse_args()
    rows = grouping.data()
    check("grouping.json", grouping.main(rows))
    check("repair.json", repair.main(rows))
    check("ranks.json", ranks.main(load("resolved.json")))
    check("controls.json", falsify.controls())
    results = independent.offline()
    if args.fetch or args.cached:
        if args.fetch:
            fetch()
        check("resolved.json", ranks.collect())
        check("native.json", native.main(args.fetch))
        check("grid.json", grouping.grid_check())
        results["raw"] = independent.raw()
        check("independent.json", results)
    else:
        saved = load("independent.json")
        del saved["raw"]
        assert results == saved
        print(
            "Checked archived counts and plans. Native source, raw moves and grid checks require --fetch or --cached."
        )


if __name__ == "__main__":
    main()
