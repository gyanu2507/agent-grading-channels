"""Summarize nested stopping rules and observed continuation on fixed traces."""

from collections import Counter, defaultdict
from statistics import median


def binary(a, b):
    return [a, b]


def group(rows):
    out = defaultdict(list)
    for k, row in rows:
        out[k].append(row)
    return out


def behavior(items):
    out = {}
    for label, rows in group((e[1], (r, e)) for r, e in items).items():
        stats = {"n": len(rows)}
        graded = [r[3] for r, e in rows if r[3] is not None]
        stats["resolved"] = binary(sum(graded), len(graded))
        stats["batch"] = sum(e[4] > 1 for r, e in rows)
        for horizon in (1, 3):
            obs = [
                (any(t < s <= t + horizon for s in r[6]), r[5] - t)
                for r, (t, *_) in rows
            ]
            stats[str(horizon)] = binary(
                sum(found for found, _ in obs),
                sum(found or left >= horizon for found, left in obs),
            )
        out[label] = stats
    return out


def rate(items):
    return binary(sum(e[1] == "f0" for _, e in items), len(items))


def zero_triggers(rows):
    return [
        (r, z)
        for r in rows
        if (z := next((e for e in r[-1] if e[1].endswith("0")), None))
    ]


def loss(items):
    later = []
    exact = []
    before_submit = 0
    for r, e in items:
        if e[1] != "f0":
            continue
        later_pass = [d for d in r[-1] if d[1] == "p0"]
        if later_pass:
            later.append(later_pass[0][0] - e[0])
            before_submit += not r[6] or min(r[6]) > later_pass[0][0]
        if any(d[5] == e[5] and d[0] > e[0] for d in later_pass):
            exact.append(r[4])
    return {
        "failure": rate(items),
        "later": len(later),
        "later_before_submit_or_no_submit": before_submit,
        "same_turn": later.count(0),
        "median_delay": median(later) if later else None,
        "same_command": len(exact),
    }


def mechanism(items):
    out = {}
    for kind, rows in group((e[2], (r, e)) for r, e in items).items():
        out[kind] = dict(Counter(e[1] for r, e in rows))
    return out


def key_checks(rows):
    first = [(r, r[-1][0]) for r in rows]
    failures = [(r, e) for r, e in first if e[1].startswith("f")]
    shared = [
        t
        for t in group((r[2], (r, e)) for r, e in failures).values()
        if len({e[1] for _, e in t}) == 2
    ]
    return {
        "first": behavior(first),
        "shared_issues": len(shared),
        "shared": behavior([v for issue in shared for v in issue]),
        "triggers": loss(zero_triggers(rows)),
    }


def report(d):
    expanded = [r for r in d["rows"] if r[-1]]
    rows = [
        [*r[:-1], keep] for r in expanded if (keep := [e for e in r[-1] if not e[6]])
    ]
    all_events = [(r, e) for r in rows for e in r[-1]]
    assert len(all_events) == d["flow"]["eligible"] - d["flow"].get("eligible_tail", 0)
    zero = zero_triggers(rows)
    out = key_checks(rows)
    out["including_tails"] = key_checks(expanded)
    out["including_tails"]["eligible"] = len(expanded)
    out["n"] = sum(d["models"].values())
    out["eligible"] = len(rows)
    out["tasks"] = len({r[2] for r in rows})
    out["events"] = mechanism(all_events)
    out["first_zero_by_command"] = mechanism(zero)
    out["action_after_submit"] = sum(
        bool(r[6]) and r[6][0] <= r[-1][-1][0] for r in rows
    )
    for idx, label in enumerate(("models", "repos")):
        result = {}
        for k, v in group((r[idx], r) for r in rows).items():
            result[k] = [len(v), *rate(zero_triggers(v))]
        out[label] = result
    a, b = rate(zero)
    omit = [(a - x) / (b - y) for _, x, y in out["repos"].values() if b > y]
    out["omit_range"] = [min(omit), max(omit)] if omit else None
    out["unique"] = key_checks(list({r[4]: r for r in reversed(rows)}.values()))
    if "overlap_including_example" in d:
        out["exclude_both"] = key_checks(
            [r for r in rows if r[0] not in {"gpt-5.2-codex", "gpt-5.2-high"}]
        )
    strict = []
    for r in rows:
        keep = [e for e in r[-1] if e[2] in ("filter", "plain") and e[4] == 1]
        if keep:
            strict.append([*r[:-1], keep])
    out["simple"] = key_checks(strict)
    out["simple"]["events"] = mechanism([(r, e) for r in strict for e in r[-1]])
    out["first_status"] = first_status(d["all_zero"])
    if "overlap_including_example" in d:
        out["no_twins_status"] = first_status(
            [r for r in d["all_zero"] if not r[0].startswith("gpt-5.2-")]
        )
    out["rules"] = errors(rows)
    out["matched_filter"] = paired_filter(rows)
    out["same_command"] = same_command(rows)
    return out


def first_status(rows):
    """Count diagnostic evidence on the first observed zero, even without a summary."""

    def counts(data):
        return dict(Counter(r[5] for r in data))

    return {
        "n": len(rows),
        "evidence": counts(rows),
        "later": counts([r for r in rows if r[7]]),
        "single": counts([r for r in rows if r[6] == 1]),
        "by_command": {k: counts(v) for k, v in group((r[4], r) for r in rows).items()},
        "by_model": {k: counts(v) for k, v in group((r[0], r) for r in rows).items()},
        "by_repository": {
            k: counts(v) for k, v in group((r[1], r) for r in rows).items()
        },
    }


def errors(rows):
    """A policy that trusts exit status can stop earlier than one requiring a clean summary."""
    first = zero_triggers(rows)
    out = {}
    for key, admit in [
        ("any", lambda _: True),
        ("exclude_filters", lambda m: not m.endswith("filter")),
        ("simple_unpiped", lambda m: m == "plain"),
    ]:
        kept = [[*r[:-1], [e for e in r[-1] if admit(e[2])]] for r in rows]
        target = zero_triggers(kept)
        out[key] = {
            "triggers": rate(target),
            "missed_clean": sum(
                any(e[1] == "p0" for e in r[-1])
                and not any(e[1] == "p0" and admit(e[2]) for e in r[-1])
                for r, _ in first
            ),
        }
    return out


def paired_filter(rows):
    matched = []
    same = {}
    for r in rows:
        events = [e for e in r[-1] if e[2] in ("filter", "plain") and e[4] == 1]
        seen = {e[2] for e in events if e[1][0] == "f"}
        if len(seen) == 2:
            matched.append(
                {
                    k: next(e[1] for e in events if e[1][0] == "f" and e[2] == k)
                    for k in seen
                }
            )
        for e in events:
            if e[1][0] == "f":
                same.setdefault(r[2], set()).add(e[2])
    return {
        "same_issue": sum(len(v) == 2 for v in same.values()),
        "within_run": dict(Counter(x["filter"] + " " + x["plain"] for x in matched)),
    }


def same_command(rows):
    totals = Counter()
    for r in rows:
        first = {}
        for event in r[-1]:
            t, signal, mode, _, batch, _, _, core = event
            if not core or batch != 1 or not signal.startswith("f"):
                continue
            first.setdefault(core, {}).setdefault(mode, (t, signal))
        pairs = [(d["filter"], d["plain"]) for d in first.values() if len(d) == 2]
        if pairs:
            totals["runs"] += 1
            totals["commands"] += len(pairs)
            totals["adjacent_runs"] += any(abs(a - b) == 1 for (a, _), (b, _) in pairs)
            for (a, x), (b, y) in pairs:
                totals[x + " " + y] += 1
                totals["filter_first" if a < b else "plain_first"] += 1
    return dict(totals)
