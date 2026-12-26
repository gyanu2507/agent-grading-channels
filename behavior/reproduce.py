"""Verify the published counts offline or regenerate them from the original archives."""

import argparse
import json
import math

from . import analysis, extract, live, sensitivity
from .extract import HERE


def same(x, y):
    if isinstance(x, dict):
        return (
            isinstance(y, dict)
            and x.keys() == y.keys()
            and all(same(v, y[k]) for k, v in x.items())
        )
    if isinstance(x, list):
        return (
            isinstance(y, list)
            and len(x) == len(y)
            and all(same(a, b) for a, b in zip(x, y, strict=True))
        )
    if type(x) != type(y):
        return False
    return (
        math.isclose(x, y, abs_tol=1e-12, rel_tol=0) if isinstance(x, float) else x == y
    )


def load(name):
    return json.loads((HERE / (name + ".json")).read_text())


def check(name, data):
    if not same(load(name), data):
        raise ValueError("Mismatch in " + name)
    print("Verified", name, flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    opt = parser.add_mutually_exclusive_group()
    opt.add_argument("--fetch", action="store_true")
    opt.add_argument("--cached", action="store_true")
    args = parser.parse_args()
    if args.cached or args.fetch:
        check(
            "smith",
            extract.combine(
                {
                    name: extract.shard(name, args.fetch)
                    for name in extract.SOURCE["files"]
                }
            ),
        )
        check("live", live.extract(args.fetch))
    check("smith_report", analysis.report(load("smith")))
    check("live_report", live.report(load("live")))
    check("sensitivity", sensitivity.check(load("live")))


if __name__ == "__main__":
    main()
