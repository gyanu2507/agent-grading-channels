"""Check derived results offline or rebuild them from verified source files."""

import argparse
import json

from . import bounds, matching, mmlu, repeat, sources, terminal
from .sources import HERE


def read(tag):
    return json.loads((HERE / (tag + ".json")).read_text())


def check(tag, d):
    if read(tag) != json.loads(json.dumps(d)):
        raise ValueError("Mismatch in " + tag)
    print("Verified", tag, flush=True)
    return d


def analyses(data, earlier, src, extra):
    if bounds.score_csv(src) != (HERE / "scorecard.csv").read_text():
        raise ValueError("Mismatch in scorecard.csv")
    yield "main", mmlu.assess(data)
    yield "ties", mmlu.assess(data, include_ties=True)
    yield "recovery", mmlu.assess(earlier)
    yield "terminal", terminal.study(src)
    pairs = matching.main(src)
    yield "matching", pairs
    yield "repeat", repeat.split(src, matched=pairs)
    assert not extra.keys() & src["table"].keys() and set(extra) < set(src["invalid"])
    expanded = dict(src, table=src["table"] | extra)
    yield (
        "extensions",
        {
            "mmlu": bounds.mmlu(data),
            "terminal": bounds.terminal(src),
            "universe": bounds.universe(src),
            "same_model": terminal.paired(src["chart"]),
            "recovered": terminal.evaluate(expanded, reps=0),
            "all_aliases": terminal.evaluate(expanded, merge=True, reps=0),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--fetch",
        action="store_true",
        help="Download missing public sources and verify hashes",
    )
    group.add_argument(
        "--cached",
        action="store_true",
        help="Rebuild using previously downloaded files",
    )
    opt = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without Python optimization")
    if opt.cached or opt.fetch:
        print("Verified source files", sources.verify(fetch=opt.fetch), flush=True)
        check("matched", mmlu.build())
        check("earlier", mmlu.build(earlier=True))
        check("trials", terminal.build())
        check("supplement", terminal.supplemental())
    for tag, d in analyses(
        *(read(k) for k in ["matched", "earlier", "trials", "supplement"])
    ):
        check(tag, d)


if __name__ == "__main__":
    main()
