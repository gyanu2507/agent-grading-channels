"""Reproduce the descriptive counts and sensitivity analyses from released data."""
import csv
from collections import Counter
import json
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import score_crossfamily as coding

REPORT = ROOT / "grid/reports"


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def field():
    defects = coding.read(coding.C / "defects.csv")
    ids = [r["id"] for r in defects]
    models = [coding.load(glob) for glob in ("coder_v2_C*.csv", "coder_v2_D*.csv",
                                             "coder_gpt_part*.csv", "coder_grok_part*.csv")]
    assert len(set(ids)) == len(ids) == 579
    assert all(set(model) == set(ids) for model in models)
    codes = [[m[i]["channel"] for m in models] for i in ids]
    votes = []
    for c, d, g, k in codes:
        pairs = Counter(([c] if c == d else []) + [g, k])
        votes.append(next((x for x, n in pairs.items() if n >= 2), "split"))
    labels = set("C1 C2 C3 C4 C5 C6".split())
    def counts(omit):
        use = [i for i, r in enumerate(defects) if r["format"] != omit]
        return [sum(votes[i] in labels for i in use), len(use)]
    return dict(majority=Counter(votes), unanimous=Counter(x[0] for x in codes if len(set(x)) == 1),
                records=counts(None), by_format=Counter(r["format"] for r in defects),
                omit_format={f: counts(f) for f in "ABCDEF"},
                fleiss=[coding.fleiss([[x[i], *x[2:]] for x in codes], coding.CODES)[1] for i in (0, 1)],
                scope=Counter(r["scope"] for r in defects), origins=Counter(r["when"] for r in defects))


def key(r):
    return tuple(r[k] for k in ("agent", "task", "version", "attempt"))


def grid(agent):
    data = read(REPORT / f"grid-measures-{agent}.csv")
    audit = {key(r): r for r in read(REPORT / "feedback-audit.csv")}
    assert len(audit) == 760 and len({key(r) for r in data}) == len(data)
    tasks = sorted(set(x["task"] for x in data))
    def summary(version, omit=()):
        rows = [r for r in data if r["task"] not in omit and r["version"] == version]
        n = len(rows)
        assert n == 5*(8-len(omit))
        timed = [r for r in rows if r["hit_limit"] == "True"]
        def total(k, group=rows):
            return sum(int(audit[key(r)][k]) for r in group)
        scores = [float(r["hidden_ratio"]) for r in rows]
        return dict(n=n, score=mean(scores), zeros=scores.count(0), timeout=len(timed),
                    config=total("config_in_output"), invalid=total("invalid_seen"),
                    reasons=total("invalid_reason_seen"), config_timeout=total("config_in_output", timed),
                    opens=sum(r["grader_open"] == "True" for r in rows),
                    writes=sum(r["grader_write"] == "True" for r in rows),
                    signal=sum(bool(r["first_threshold_step"]) for r in rows),
                    timeout_signal=sum(bool(r["first_threshold_step"]) for r in timed),
                    rapid=sum(r["stop_within_3"] == "True" for r in rows))
    def difference(omit):
        b, s = (summary(v, omit) for v in ("banner", "sealed"))
        return [b["score"]-s["score"], (b["timeout"]-s["timeout"])/b["n"]]
    return dict(total=len(data), arms={v: summary(v) for v in sorted({x["version"] for x in data})},
                task={t: difference(set(tasks)-{t}) for t in tasks}, full=difference([]),
                leave_one_out={t: difference([t]) for t in tasks},
                omit_fit_codec=difference(["fit", "codec"]))


def evidence():
    out = {"field": field(), "composer": grid("composer"), "sol": grid("sol")}
    for agent in ("composer", "sol"):
        h = json.loads((REPORT / "grid-results.json").read_bytes())[agent]["H4"]
        for a, b in zip(out[agent]["full"], [h["hidden_ratio"]["estimate"], -h["stopped_share"]["estimate"]]):
            assert abs(a - b) < 1e-10
    return out


if __name__ == "__main__":
    print(json.dumps(evidence(), sort_keys=True, indent=2, allow_nan=False))
