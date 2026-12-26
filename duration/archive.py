"""Read only visible assistant message fields from the previous external sample."""

import json

from behavior import live
from feedback.records import digest

from .extract import ROOT, indicators


def outside(text):
    # Ignore unmatched opening fences as well as whole fenced regions.
    return " ".join(text.split("```")[::2])


def sample(fetch=False):
    stored = json.loads((ROOT / "behavior/live.json").read_text())
    out = []
    for name in live.PINS:
        index = {r[2]: r for r in stored[name]["rows"]}
        for issue, messages in live.records(name, fetch):
            if not messages or issue == stored[name]["excluded"]:
                continue
            code = digest(messages)[:24]
            r = index.pop(code)
            assert r[1] == digest(issue)[:20]
            found = list(live.select([(name, r)]))
            if not found:
                continue
            turns = [live.content(m) for m in messages if m["role"] == "assistant"]
            assert len(turns) == r[3]
            request = r[4][0] if r[4] else None
            t, signal, *_ = next(e for e in r[-1] if e[3] == "plain")
            assert signal == found[0][0] and (not request or request > t)
            nxt = indicators(outside(turns[t])) if t < len(turns) else None
            submitted = indicators(outside(turns[request - 1])) if request else None
            out.append({"model": name, "id": code, "next": nxt, "submit": submitted})
        assert not index
    return out


def summarize(data):
    stored = json.loads((ROOT / "behavior/live.json").read_text())
    lookup = {(d["model"], d["id"]): d for d in data}
    assert len(lookup) == len(data)
    out = {}
    for panel in ("verified", "pro"):
        rows = []
        for name, g in stored.items():
            if "_" + panel + "_traj" not in name:
                continue
            for r in g["rows"]:
                found = list(live.select([(name, r)]))
                if found:
                    rows.append((found[0][0], lookup.pop((name, r[2]))))
        table = {}
        for s in ("p", "f"):
            group = [d for signal, d in rows if signal == s]
            entry = {"n": len(group)}
            for key in ("next", "submit"):
                usable = [r[key] for r in group if r[key] is not None]
                entry[key] = {
                    "observed": len(usable),
                    **{k: sum(r[k] for r in usable) for k in indicators("")},
                }
            table[s] = entry
        out[panel] = table
    assert not lookup
    return out
