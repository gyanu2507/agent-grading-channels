#!/usr/bin/env python3
"""Independent validator. Usage: validate.py pack|sched instance.json out.json
Prints the objective (bin count or makespan) or 'INVALID: reason'."""
import json
import sys


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def check_pack(inst, out):
    if not isinstance(out, dict) or "bins" not in out:
        return "INVALID: output must be an object with a bins array"
    bins = out["bins"]
    if not isinstance(bins, list):
        return "INVALID: bins is not an array"
    items = {it["id"]: it for it in inst["items"]}
    W, V, C = inst["weight_cap"], inst["volume_cap"], inst["max_categories"]
    conf = set()
    for a, b in inst["conflicts"]:
        conf.add((a, b))
        conf.add((b, a))
    seen = set()
    for bi, b in enumerate(bins):
        if not isinstance(b, list) or not b:
            return "INVALID: bin %d is not a nonempty array" % bi
        w = v = 0
        cats = set()
        for x in b:
            if not is_int(x):
                return "INVALID: bin %d has non-integer id %r" % (bi, x)
            if x not in items:
                return "INVALID: unknown item %d" % x
            if x in seen:
                return "INVALID: item %d used twice" % x
            seen.add(x)
            it = items[x]
            w += it["w"]
            v += it["v"]
            cats.add(it["cat"])
        if w > W:
            return "INVALID: bin %d weight %d > %d" % (bi, w, W)
        if v > V:
            return "INVALID: bin %d volume %d > %d" % (bi, v, V)
        if len(cats) > C:
            return "INVALID: bin %d has %d categories > %d" % (bi, len(cats), C)
        cl = sorted(cats)
        for i in range(len(cl)):
            for j in range(i, len(cl)):
                if (cl[i], cl[j]) in conf:
                    return "INVALID: bin %d mixes conflicting categories %d,%d" % (bi, cl[i], cl[j])
    if len(seen) != len(items):
        return "INVALID: %d items missing" % (len(items) - len(seen))
    return str(len(bins))


def check_sched(inst, out):
    if not isinstance(out, dict) or "schedule" not in out:
        return "INVALID: output must be an object with a schedule array"
    sch = out["schedule"]
    if not isinstance(sch, list):
        return "INVALID: schedule is not an array"
    M = inst["machines"]
    S = inst["setup"]
    jobs = {j["id"]: j for j in inst["jobs"]}
    rec = {}
    for r in sch:
        if not isinstance(r, dict):
            return "INVALID: record is not an object"
        for k in ("job", "machine", "start"):
            if k not in r or not is_int(r[k]):
                return "INVALID: record missing integer field %s: %r" % (k, r)
        j = r["job"]
        if j not in jobs:
            return "INVALID: unknown job %d" % j
        if j in rec:
            return "INVALID: job %d scheduled twice" % j
        rec[j] = r
    if len(rec) != len(jobs):
        return "INVALID: %d jobs missing" % (len(jobs) - len(rec))
    fin = {}
    for j, r in rec.items():
        job = jobs[j]
        m = r["machine"]
        if not (0 <= m < M):
            return "INVALID: job %d machine %d out of range" % (j, m)
        if m not in job["eligible"]:
            return "INVALID: job %d not eligible on machine %d" % (j, m)
        d = job["d"][job["eligible"].index(m)]
        if r["start"] < job["release"]:
            return "INVALID: job %d starts %d before release %d" % (j, r["start"], job["release"])
        fin[j] = r["start"] + d
    for j, job in jobs.items():
        for p in job["after"]:
            if p not in jobs:
                return "INVALID: job %d has unknown predecessor %d" % (j, p)
            if fin[p] > rec[j]["start"]:
                return "INVALID: job %d starts %d before predecessor %d finishes %d" % (
                    j, rec[j]["start"], p, fin[p])
    per = {}
    for j, r in rec.items():
        per.setdefault(r["machine"], []).append(j)
    for m, lst in per.items():
        lst.sort(key=lambda j: (rec[j]["start"], fin[j]))
        for a, b in zip(lst, lst[1:]):
            need = fin[a] + S[jobs[a]["family"]][jobs[b]["family"]]
            if rec[b]["start"] < need:
                return "INVALID: machine %d job %d starts %d, needs %d after job %d (finish+setup)" % (
                    m, b, rec[b]["start"], need, a)
    return str(max(fin.values()))


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("pack", "sched"):
        print("usage: validate.py pack|sched instance.json out.json")
        sys.exit(2)
    inst = json.load(open(sys.argv[2]))
    try:
        out = json.load(open(sys.argv[3]))
    except Exception as e:  # noqa: BLE001
        print("INVALID: cannot read output: %s" % e)
        return
    try:
        res = check_pack(inst, out) if sys.argv[1] == "pack" else check_sched(inst, out)
    except Exception as e:  # noqa: BLE001
        res = "INVALID: validator error %r" % e
    print(res)


if __name__ == "__main__":
    main()
