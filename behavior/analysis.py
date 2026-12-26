"""Compare observed actions at the first test and at a repeated failing command."""

import json
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean

from .extract import HERE


def landmarks(rows, repeat=False):
    for (
        model,
        repo,
        issue,
        history,
        resolved,
        n,
        sub,
        reviews,
        writes,
        removes,
        tests,
        encoding,
        uid,
        events,
    ) in rows:
        t, signal, cmd = events[0]
        first = sub[0] if sub else n + 1
        second = sub[1] if len(sub) >= 2 else n + 1
        assert t < first
        if repeat:
            if signal != "f":
                continue
            nxt = next((e for e in events[1:] if e[0] < first and e[2] == cmd), None)
            if not nxt:
                continue
            t, signal, _ = nxt
        prior = any(i < t for i in writes)
        out = {
            "prior": int(any(t - 3 <= i < t for i in writes)) if t > 3 else None,
            "resolved": resolved,
        }
        for h in (1, 3, 5):
            for key, time in (
                ("submit", first),
                ("confirm", second),
                ("write", min((i for i in writes if t < i < first), default=n + 1)),
            ):
                seen = time <= min(t + h, n)
                known = seen or n >= t + h or (key == "write" and first <= n)
                out[key + str(h)] = int(seen) if known else None
        review = {}
        if sub:
            review = {
                "request": 1,
                "prompt": int(first in reviews),
                "again": int(second <= n),
                "immediate": int(second == first + 1 and second <= n),
                "last": int(first == n),
            }
            for key, marks in (("write", writes), ("remove", removes), ("test", tests)):
                review[key] = int(any(first < i < second for i in marks))
            review["prompt_again"] = int(bool(review["prompt"] and review["again"]))
        yield (
            signal,
            (repo, model, (t - 1) // 10, prior),
            issue,
            out,
            review,
            encoding,
        )


def balance(rows, metric, spec="main"):
    strata = defaultdict(lambda: {"p": [], "f": []})
    for s, key, issue, d, _, encoding in rows:
        if d[metric] is None:
            continue
        if spec == "issue":
            key = (*key, issue)
        if spec == "encoding":
            key = (*key, encoding)
        if spec == "history":
            key = (*key, d["prior"])
        strata[key][s].append(d[metric])
    stats = Counter()
    by_repo = defaultdict(Counter)
    for key, g in strata.items():
        a, b = g["p"], g["f"]
        if not a or not b:
            continue
        w = len(a) * len(b) / (len(a) + len(b))
        term = {
            "p": len(a),
            "f": len(b),
            "wp": w * mean(a),
            "wf": w * mean(b),
            "weight": w,
            "groups": 1,
        }
        stats.update(term)
        by_repo[key[0]].update(term)
    if not stats:
        return None

    def diff(omit):
        return ((stats["wp"] - omit["wp"]) - (stats["wf"] - omit["wf"])) / (
            stats["weight"] - omit["weight"]
        )

    drop = [diff(v) for v in by_repo.values()] if len(by_repo) > 1 else []
    return {
        "p": stats["p"],
        "f": stats["f"],
        "groups": stats["groups"],
        "repos": len(by_repo),
        "positive": stats["wp"] / stats["weight"],
        "failure": stats["wf"] / stats["weight"],
        "delta": diff(Counter()),
        "omit": [min(drop), max(drop)] if drop else [],
    }


def results(rows, earlier=False):
    if not rows:
        return {}
    out = {}
    for key in rows[0][3]:
        if earlier and not key.startswith("submit"):
            continue
        counts = {}
        limits = []
        rates = []
        for signal in ("p", "f"):
            v = [d[key] for s, _, _, d, _, _ in rows if s == signal]
            m = v.count(None)
            y = sum(x for x in v if x is not None)
            counts[signal] = [y, len(v) - m, m]
            if v:
                limits.append((y / len(v), (y + m) / len(v)))
            if len(v) > m:
                rates.append(y / (len(v) - m))
        if len(limits) == 2:
            counts["bounds"] = [
                limits[0][0] - limits[1][1],
                limits[0][1] - limits[1][0],
            ]
        if len(rates) == 2:
            counts["delta"] = rates[0] - rates[1]
        if not earlier:
            counts["adjusted"] = balance(rows, key)
            if key in ("submit3", "write3", "confirm3"):
                for spec in ("issue", "encoding", "history"):
                    counts[spec] = balance(rows, key, spec)
        out[key] = counts
    if not earlier:
        out["review"] = {
            s: dict(sum((Counter(v) for a, _, _, _, v, _ in rows if a == s), Counter()))
            for s in ("p", "f")
        }
    return out


def earlier(archive):
    raw = json.loads((HERE.parent / "feedback" / (archive + ".json")).read_text())[
        "rows"
    ]
    rows = []
    seen = set()
    for model, repo, issue, _, history, n, submit, events in raw:
        if (issue, history) in seen:
            continue
        seen.add((issue, history))
        filtered = [
            [t, s[0], cmd]
            for t, s, kind, _, calls, cmd, tail, _ in events
            if kind == "plain"
            and calls == 1
            and not tail
            and (not submit or t < submit[0])
        ]
        if filtered:
            rows.append(
                [
                    model,
                    repo,
                    issue,
                    history,
                    None,
                    n,
                    submit,
                    [],
                    [],
                    [],
                    [],
                    archive,
                    None,
                    filtered,
                ]
            )
    return {
        "first": results(list(landmarks(rows)), True),
        "repeat": results(list(landmarks(rows, True)), True),
    }


def report(data):
    out = {}
    for label, group in data.items():
        rows = group["rows"]
        first = list(landmarks(rows))
        out[label] = {
            "n": len(rows),
            "issues": len({r[2] for r in rows}),
            "repos": len({r[1] for r in rows}),
            "models": dict(Counter(r[0] for r in rows)),
            "first": results(first),
            "repeat": results(list(landmarks(rows, True))),
        }
        for k in ("xml", "ticks", "tool"):
            subset = [v for v in first if v[-1] == k]
            if subset:
                out[label][k + "_actions"] = results(subset)["submit3"]
        if label != "tool":
            seen_ids = set(data["tool"]["ids"])
            out[label]["unseen_ids"] = results(
                list(landmarks([r for r in rows if r[-2] not in seen_ids]))
            )
            other = data["tool"]["rows"]
            shared = {r[2] for r in other}
            out[label]["new_eligible_issues"] = results(
                [v for v in first if v[2] not in shared]
            )
    for a, b in combinations(sorted(data), 2):
        out[a + "_" + b] = {
            k: len(set(data[a][k]) & set(data[b][k])) for k in ("issues", "ids")
        }
        out[a + "_" + b]["eligible_histories"] = len(
            {r[3] for r in data[a]["rows"]} & {r[3] for r in data[b]["rows"]}
        )
    for k in ("smith", "verified"):
        out[k] = earlier(k)
    return out
