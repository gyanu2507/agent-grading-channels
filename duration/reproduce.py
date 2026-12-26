"""Rebuild summaries and check optional original inputs."""

import argparse
import json

from behavior.reproduce import same

from . import analysis, archive, bounds, curve, extract
from .extract import HERE


def load(name):
    return json.loads((HERE / (name + ".json")).read_text())


def check(name, result):
    if not same(load(name), result):
        raise ValueError("Mismatch in " + name)
    print("Verified", name, flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--fetch", action="store_true")
    g.add_argument("--cached", action="store_true")
    p.add_argument("--private", action="store_true")
    args = p.parse_args()
    if args.private:
        check("records", extract.private())
    if args.cached or args.fetch:
        check("external", archive.sample(args.fetch))
    records = analysis.read()
    check("tests", analysis.report(records))
    check("bounds", bounds.report(records))
    check("transport", archive.summarize(load("external")))
    check("curve", curve.report())


if __name__ == "__main__":
    main()
