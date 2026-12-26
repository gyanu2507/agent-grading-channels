"""Lower confidence limits for an induced word on paths that would remain rapid."""

import csv

from causal.free import margin

from .analysis import panels
from .extract import ROOT, measures

CONDITIONS = ("any", "rapid", "no_check", "rapid_no_check", "rapid_quiet")
WORDS = ("word", "literal", "other")


def overlap(n, m, x, y, tests):
    # Each tail has error at most 1/(40 * tests). Missing positive evidence counts as zero.
    a = margin(n, m, x, 40 * tests)[0]
    b = margin(n, n - m, y, 40 * tests)[0]
    treated = max(0, x + (b - y) - m)
    controls = max(0, y + (a - x) - (n - m))
    return {
        "margin_a": a,
        "margin_b": b,
        "offered": treated,
        "controls": controls,
        "total": treated + controls,
    }


def follow():
    rows = {}
    for study, name in (("replication", "post-reply"), ("confirm", "activity")):
        with (ROOT / "grid" / study / (name + ".csv")).open() as f:
            for r in csv.DictReader(f):
                key = (study, r.get("agent", "sol"), r["task"], int(r["attempt"]))
                assert key not in rows
                rows[key] = r["later_calls"] == "0"
    assert len(rows) == 278
    return rows


def flags(records, version, quiet):
    groups = panels(records, version)
    free = [r for r in records if r["study"] != "live"]
    for r, (_, _, out, _) in zip(free, groups["pooled"], strict=True):
        out["any"] = 1
        out["no_check"] = 1 - out["recheck"]
        out["rapid_no_check"] = out["rapid"] * out["no_check"]
        out["rapid_quiet"] = out["rapid_no_check"] * quiet[(r["study"], *r["key"])]
    return groups


def report(records):
    q = follow()
    groups = flags(records, "native", q)
    samples = {
        k: groups[k] for k in ("pooled", "replication", "confirm", "sol", "composer")
    }
    for k in ("final", "trajectory"):
        samples[k] = flags(records, k, q)["pooled"]
    confirmed = measures("confirm")
    matched = []
    captured = []
    tags = []
    for r, (key, arm, d, clock) in zip(
        [r for r in records if r["study"] == "confirm"], groups["confirm"], strict=True
    ):
        ref = confirmed.pop(tuple(r["key"]))
        assert r["complete"] and r["agree"]
        if ref["snapshot"] == "1":
            assert ref["changed"] in ("0", "1")
            tags.append((r["key"][1], int(ref["wave"])))
            captured.append((key, arm, d, clock))
            copy = d.copy()
            for cond in CONDITIONS:
                copy[cond] *= int(ref["changed"] == "0")
            matched.append((key, arm, copy, clock))
    assert not confirmed and len(matched) == 151
    samples["same_file"] = matched
    samples["captured"] = captured
    omitted = {
        f"{label}_{v}": [
            row for row, tag in zip(matched, tags, strict=True) if tag[j] != v
        ]
        for j, label in enumerate(("task", "wave"))
        for v in sorted({tag[j] for tag in tags})
    }
    family = len(samples) * len(WORDS) * len(CONDITIONS) + 2 * len(omitted)
    assert family == 165
    output = {}
    for label, rows in samples.items():
        m = sum(a for _, a, _, _ in rows)
        n = len(rows)
        table = {}
        for word in WORDS:
            table[word] = {}
            for cond in CONDITIONS:
                x, y = [
                    sum(d[cond] and d[word] == arm for _, a, d, _ in rows if a == arm)
                    for arm in (1, 0)
                ]
                table[word][cond] = {
                    "cells": [x, y],
                    "individual": overlap(n, m, x, y, 1),
                    "simultaneous": overlap(n, m, x, y, family),
                }
        output[label] = {"n": n, "m": m, "bounds": table}
    stress = {}
    for word in ("word", "literal"):
        omit = {}
        for k, rows in omitted.items():
            m = sum(a for _, a, _, _ in rows)
            x, y = [
                sum(
                    d["rapid_no_check"] and d[word] == arm
                    for _, a, d, _ in rows
                    if a == arm
                )
                for arm in (1, 0)
            ]
            omit[k] = {
                "counts": [len(rows), m, x, y],
                "lower": overlap(len(rows), m, x, y, family)["total"],
            }
        focal = output["same_file"]
        x, y = focal["bounds"][word]["rapid_no_check"]["cells"]
        n, m = focal["n"], focal["m"]
        bad = []
        for errors in range(x + y + 1):
            low = min(
                max(
                    0,
                    margin(n, m, x - i, 40 * family)[0]
                    + margin(n, n - m, y - errors + i, 40 * family)[0]
                    - n,
                )
                for i in range(max(0, errors - y), min(errors, x) + 1)
            )
            bad.append(low)
            if not low:
                break
        stress[word] = {"omit": omit, "error_curve": bad}
    return {"comparisons": family, "groups": output, "sensitivity": stress}
