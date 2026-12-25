"""Verify the release offline or include source reconstruction with DuckDB."""

import argparse
import json
import sys

from joint import native

from . import archives, missing, schedules, sources, stability, synthesis, translation
from .sources import HERE


def load(name):
    return json.loads((HERE / (name + ".json")).read_text())


def check(name, value):
    if json.loads(json.dumps(value, allow_nan=False)) != load(name):
        raise ValueError("Mismatch in " + name)
    print("Checked", name, flush=True)


def summary(records):
    files = records["files"]
    native_keys = {1627, 3718}
    out = translation.totals(files)
    out["constraints"] = sum(v["constraints"] for v in files.values())
    out["possible"] = out["pairs"] - out["conflicts"]
    out["instruction_max"] = out["constraints"] - out["conflicts"]
    for group, conflict in [("english_conflict", True), ("english_compatible", False)]:
        out[group] = {
            field: sum(
                sum((k in native_keys) == conflict for k in v[field])
                for v in files.values()
            )
            for field in ["paired_keys", "conflicts"]
        }
    for k in ["comma_removed_pass", "extra_mark_pass_only_revised"]:
        out[k] = sum(v[k] for v in files.values())
    assert len(files) == 305
    for v in files.values():
        assert v["unique"] == v["n"]
        assert set(v["conflicts"]) <= set(v["paired_keys"])
        assert v["pairs"] == len(v["paired_keys"]) == len(set(v["paired_keys"]))
        assert v["constraints"] == 2 * v["pairs"] + len(
            native_keys & set(v["paired_keys"])
        )
    return out


def main():
    if not __debug__ or sys.version_info < (3, 12):
        raise RuntimeError("Use Python 3.12+ with assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--fetch", action="store_true")
    opts.add_argument("--cached", action="store_true")
    args = parser.parse_args()
    check("schedules", schedules.study(load("streams")))
    check("bounds", missing.report(load("partial")))
    check("aggregate", summary(load("translated")))
    check("answers_report", stability.report(load("answers")))
    check("historical_report", stability.report(load("historical"), load("version")))
    if not args.fetch and not args.cached:
        print(
            "Use --fetch or --cached to verify raw sources, native checks and witnesses."
        )
        return
    sources.check(args.fetch)
    sources.historical_rows(args.fetch)
    sources.revised(args.fetch)
    native.sources(args.fetch)
    check("streams", schedules.generate())
    check(
        "translated",
        {"files": translation.translations(args.fetch), "prior": translation.prior()},
    )
    check("synthesis", synthesis.report())
    check("answers", archives.report())
    old = archives.report(True)
    check("historical", old)
    check("version", stability.crosscheck(old))
    check("partial", missing.score())


if __name__ == "__main__":
    main()
