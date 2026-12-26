"""Verify the published ordering with --private, or check its implications offline."""

import argparse
import json

from . import analysis, clocks


def check(name, result):
    stored = json.loads((analysis.HERE / (name + ".json")).read_text())
    if stored != result:
        raise ValueError("Mismatch in " + name)
    print("Verified", name, flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private", action="store_true")
    args = p.parse_args()
    if args.private:
        check("order", clocks.report())
        check("margins", clocks.margin_report())
    check("results", analysis.report())
    check("sensitivity", analysis.sensitivity())


if __name__ == "__main__":
    main()
