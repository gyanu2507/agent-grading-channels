"""Compare visible qualification during a trial with threshold attainment at final grading."""
from collections import Counter
from csv import DictReader
from fractions import Fraction
import json
from math import comb
from pathlib import Path
from statistics import mean


def read(path):
    with path.open() as stream:
        return list(DictReader(stream))


def fraction(k):
    if not 0 <= k <= 10:
        raise ValueError("Expected a count from zero to ten")
    return Fraction(comb(k, 5), comb(10, 5))


def key(r):
    return r["agent"], r["task"], int(r["attempt"])


def join(measures, counts):
    by_key = {key(r):r for r in counts}
    assert len(by_key) == len(counts) == len(measures) == 192
    result = []
    for r in measures:
        derived = by_key.pop(key(r))
        assert bool(r["score"]) == bool(derived["hidden_cleared"])
        assert r["offer"] in ("","0","1")
        for field in ("subsequent_checks","changed_checks"):
            assert bool(r["offer"]) == bool(derived[field])
        if r["offer"]:
            assert 0 <= int(derived["changed_checks"]) <= int(derived["subsequent_checks"]) < int(r["checks"])
        row = {**r, **derived}
        if r["score"]:
            row["fraction"] = fraction(int(derived["hidden_cleared"]))
        result.append(row)
    assert not by_key
    return result


def describe(rows):
    observed = [r for r in rows if "fraction" in r]
    result = dict(n=len(rows), graded=len(observed))
    if rows and all(r["offer"] for r in rows):
        result.update(rechecked=sum(int(r["subsequent_checks"])>0 for r in rows),
                      changed=sum(int(r["changed_checks"])>0 for r in rows))
    if observed:
        k = [int(r["hidden_cleared"]) for r in observed]
        total = sum(r["fraction"] for r in observed)
        missing = len(rows)-len(observed)
        result.update(cleared=sum(k),all_ten=k.count(10),below_five=sum(x<5 for x in k),
                      five=float(total/len(observed)), all_panels=sum(comb(x,5) for x in k),
                      per_example=mean(k)/10, histogram=dict(sorted(Counter(k).items())))
        if missing:
            result["missing_bounds"] = [float((total + x)/len(rows)) for x in (0,missing)]
    return result


def report(rows):
    eligible = [r for r in rows if r["offer"]]
    other = [r for r in rows if not r["offer"] and r["score"]]
    tasks = sorted({r["task"] for r in rows})
    return dict(qualified=describe(eligible), other_graded=describe(other),
                never_checked=describe([r for r in other if int(r["checks"])==0]),
                checked_without_qualifying=describe([r for r in other if int(r["checks"])>0]),
                arms={label:describe([r for r in eligible if r["offer"]==a])
                      for a,label in [("1","offer"),("0","control")]},
                agents={a:describe([r for r in eligible if r["agent"]==a]) for a in ("sol","composer")},
                by_task={t:dict(qualified=describe([r for r in eligible if r["task"]==t]),
                                other=describe([r for r in other if r["task"]==t])) for t in tasks},
                leave_out={t:describe([r for r in eligible if r["task"]!=t])["five"] for t in tasks})


def replay_summary(rows, replay):
    source = {key(r):r for r in rows}
    assert len(source) == len(rows) == len(replay)
    counts = {}
    for r in replay:
        observed = source.pop(key(r))
        active, hard, met, original, capped = (int(r[x]) for x in
            ("active","above_reference","above_met","original","capped"))
        assert 0 <= active <= int(observed["checks"]) and 0 <= met <= hard <= 5
        assert original == bool(observed["offer"]) and original <= capped <= int(active>0)
        assert not original or met == hard
        assert hard or original == capped
        group = counts.setdefault(r["task"],dict(above_reference=hard,checked=0,requests=0,
                                                  any_above_met=0,original=0,capped=0))
        assert group["above_reference"] == hard
        group["any_above_met"] += int(met>0)
        group["checked"] += int(active>0)
        group["requests"] += active
        group["original"] += original
        group["capped"] += capped
    assert not source
    return counts


def analysis(base):
    rows = join(read(base/"measures.csv"),read(base/"transfer.csv"))
    result = report(rows)
    result["replay"] = replay_summary(rows,read(base/"visible-replay.csv"))
    return result


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    base = here if (here/"measures.csv").exists() else here.parent/"grid/replication"
    print(json.dumps(analysis(base), indent=2, allow_nan=False))
