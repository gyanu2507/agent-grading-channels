"""Compare saved reports. Network access and native comparator replay are opt-in."""

import argparse
import json

from . import behavior, comparison, native, ordering, policies, proof, sources
from .fresh import HERE, generate


def check(name, data):
    if json.loads(json.dumps(data, allow_nan=False)) != json.loads(
        (HERE / name).read_text()
    ):
        raise ValueError(f"Mismatch in {name}")
    print(f"Verified {name}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Download and verify pinned upstream inputs",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Rebuild streams and native checks from downloaded inputs",
    )
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    for module in (behavior, comparison, native, ordering, policies):
        check(module.__name__.split(".")[-1] + ".json", module.report())
    if args.fetch:
        assert sources.main() == 82
    if args.fetch or args.rebuild:
        check("proof.json", proof.run())
    if args.rebuild:
        from . import arith, classic, mlagent

        expected = list(
            map(json.loads, (HERE / "streams.jsonl").read_text().splitlines())
        )
        actual = [
            r
            for family in ("warehouse", "wt40", "wt50", "qap")
            for r in generate(family)
        ]
        assert expected == actual
        print("Regenerated all 280 streams.", flush=True)
        check("puzzles.json", arith.native())
        check("episodes.json", classic.main())
        check("comparator.json", mlagent.check())


if __name__ == "__main__":
    main()
