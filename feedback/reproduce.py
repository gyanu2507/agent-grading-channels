"""Recompute both archive reports. Use --cached or --fetch for a source rebuild."""

import argparse
import json

from . import transport
from .analysis import report
from .records import extract_smith, extract_verified
from .sources import HERE, sources


def read(name):
    return json.loads((HERE / (name + ".json")).read_text())


def check(name, observed):
    if read(name) != observed:
        raise ValueError("Mismatch in " + name)
    print("Verified", name, flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--cached", action="store_true")
    group.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.fetch or args.cached:
        check("hashes", sources(args.fetch))
        check("verified", extract_verified())
        check("smith", extract_smith())
    for k in ["verified", "smith"]:
        check(k + "_report", report(read(k)))
    check("transport", transport.report(read("verified"), read("smith")))


if __name__ == "__main__":
    main()
