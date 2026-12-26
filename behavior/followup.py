"""Separate continued testing from resubmission and decompose forecast errors."""

import re
from collections import Counter
from statistics import mean

from feedback.parser import FILTER, PYTEST
from feedback.records import digest

RUN = re.compile(PYTEST)
FILE = re.compile(r"(?:[\w.-]+/)*[\w.-]+\.py(?:::[\w.\[\]-]+)*")
FLAGS = {
    "-x",
    "-q",
    "-qq",
    "-v",
    "-vv",
    "-vvv",
    "-s",
    "--disable-warnings",
    "--no-header",
    "--no-summary",
    "--disable-pytest-warnings",
    "--quiet",
    "--verbose",
    "--exitfirst",
}


def selectors(cmd):
    left = FILTER.sub("", cmd).strip().removesuffix("2>&1").strip()
    run = RUN.search(left)
    if not run:
        return []
    paths = set()
    for word in left[run.end() :].split():
        if word in FLAGS or re.fullmatch(
            r"--(?:tb|maxfail|color|durations)=[\w-]+", word
        ):
            continue
        if not FILE.fullmatch(word) or ".." in word.split("/"):
            return []
        paths.add(digest(word.split("::")[0].removeprefix("./"))[:20])
    return sorted(paths)


def race(rows):
    counts = {"p": Counter(), "f": Counter()}
    for _, (_, _, _, n, sub, calls, events) in rows:
        stop = sub[0] if sub else n + 1
        ev = next((e for e in events if e[3] == "plain" and e[0] < stop), None)
        if ev is None:
            continue
        t, s, cmd, _, _ = ev
        x = counts[s]
        x["total"] += 1
        follow = next((c for c in calls if t < c[0] < stop and c[0] <= t + 5), None)
        if not follow:
            if stop <= min(n, t + 5):
                x["submit"] += 1
            elif n < t + 5:
                x["censored"] += 1
            else:
                x["other"] += 1
        elif follow[1] == cmd:
            x["repeat"] += 1
        else:
            x["changed"] += 1
            before = set(next(c[2] for c in calls if c[0] == t))
            after = set(follow[2])
            if before and after:
                x["comparable"] += 1
                x["disjoint"] += int(before.isdisjoint(after))
                x["new_file"] += int(bool(after - before))
    return {k: dict(v) for k, v in counts.items()}


def decompose(records, forecast, base):
    known = [
        (s, d["submit"]) for s, _, _, d, _, _ in records if d["submit"] is not None
    ]
    cells = [[y for s, y in known if s == k] for k in ("p", "f")]
    if not all(cells):
        return {}
    w = len(cells[0]) / len(known)
    d = mean(cells[0]) - mean(cells[1])
    g = forecast["p"] - forecast["f"]
    mu = mean(y for _, y in known)
    pred = forecast["f"] + w * g
    level = (pred - mu) ** 2 - (base - mu) ** 2
    separation = w * (1 - w) * g * (g - 2 * d)
    return {
        "level": level,
        "separation": separation,
        "excess": level + separation,
        "break_even": 2 * d,
    }
