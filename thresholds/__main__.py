"""Read one JSON document from a file or standard input."""

import argparse
import json
import sys
from decimal import Decimal

from . import finite, joint, panel, risk


def unique_keys(items):
    out = {}
    for k, v in items:
        if k in out:
            raise ValueError(f"Duplicate field {k}")
        out[k] = v
    return out


def main():
    commands = {"panel": panel, "joint": joint, "risk": risk, "finite": finite}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=commands)
    parser.add_argument(
        "path", nargs="?", type=argparse.FileType("r"), default=sys.stdin
    )
    parser.add_argument(
        "--require-feasible",
        action="store_true",
        help="Exit 1 on a blocked or unresolved decision",
    )
    args = parser.parse_args()
    if args.require_feasible and args.command not in ("panel", "joint"):
        parser.error("--require-feasible needs a panel or joint decision")
    try:
        options = json.load(
            args.path, parse_float=Decimal, object_pairs_hook=unique_keys
        )
        result = commands[args.command](**options)
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, default=str))
    if args.require_feasible and result["status"] != "feasible":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
