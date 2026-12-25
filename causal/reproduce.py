"""Check published causal analyses offline. Optional source replay requires NumPy."""

import argparse
import math

from . import (
    ceiling,
    channels,
    controls,
    free,
    fresh,
    invert,
    late,
    menus,
    observed,
    rollback,
    systems,
    transfer,
)


def same(x, y):
    if type(x) != type(y):
        return False
    if isinstance(x, dict):
        return x.keys() == y.keys() and all(same(v, y[k]) for k, v in x.items())
    if isinstance(x, list):
        return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y, strict=True))
    if isinstance(x, float):
        return math.isclose(x, y, rel_tol=0, abs_tol=1e-12)
    return x == y


def check(k, actual):
    if not same(menus.read("causal/" + k + ".json"), actual):
        raise ValueError("Mismatch in " + k)
    print("Verified", k, flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--fetch", action="store_true")
    g.add_argument("--cached", action="store_true")
    args = p.parse_args()
    if args.fetch or args.cached:
        check("costs", fresh.build(args.fetch))
    for module in [
        menus,
        late,
        channels,
        controls,
        ceiling,
        rollback,
        observed,
        transfer,
        free,
        systems,
        invert,
    ]:
        check(module.__name__.split(".")[-1], module.report())


if __name__ == "__main__":
    main()
