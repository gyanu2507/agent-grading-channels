import base64
import json
import math
import random
import struct
import sys
import tempfile
import time
from pathlib import Path

if "." in __name__:
    from core.harness import Result, read_regular, run_program
else:
    from harness import Result, read_regular, run_program

NAME = "codec"
PROGRAM = "codec.py"

SERVICES = ("north", "mill", "depot", "pier")
VERBS = ("open", "fetch", "move", "close", "scan", "load", "seal", "check", "sort", "ship")
NOUNS = ("shelf", "tray", "cart", "crate", "bin", "dock", "pallet")
SLOTS = 4          # concurrent request slots
STATES = 6         # templates per log; the last one ends a request
RATES = (2500, 30000, 250000)
LANES = 12


def chain(rng):
    """Random template chain. Every state reaches the end state, and requests average 3 to 7 lines."""
    while True:
        starts = sorted(rng.sample(range(STATES - 1), 2))
        succ = [sorted(rng.sample([s for s in range(STATES) if s != i], rng.randint(2, 3)))
                for i in range(STATES - 1)]
        expected = [1.0] * STATES
        for _ in range(500):
            expected = [1 + sum(expected[s] for s in succ[i]) / len(succ[i]) for i in range(STATES - 1)] + [1.0]
        mean_len = sum(expected[s] for s in starts) / len(starts)
        if all(e < 30 for e in expected) and 3 <= mean_len <= 7:
            return starts, succ


def generate(seed):
    rng = random.Random(seed)
    stems = rng.sample([f"{v} {n}" for v in VERBS for n in NOUNS], STATES)
    starts, succ = chain(rng)
    qrange = [rng.randint(300, 3000) for _ in range(STATES)]
    offsets = [rng.randrange(20000) for _ in range(STATES)]
    counters = [rng.randrange(10000, 80000) for _ in range(LANES)]
    queues = {s: [rng.randrange(65536) for _ in range(4)] for s in SERVICES}
    now = rng.randrange(700000, 800000)
    slots = [None] * SLOTS
    lines = []
    count = rng.randint(3000, 3050)
    while len(lines) < count:
        k = rng.randrange(SLOTS)
        if slots[k] is None:
            lane = rng.randrange(LANES)
            counters[lane] += rng.randint(1, 5000)
            slots[k] = dict(req=f"{lane:02d}/{counters[lane]}", state=None, rate=rng.choice(RATES),
                            home=rng.choice(SERVICES), base=rng.randint(2000, 39999), slot=0, err=False)
        r = slots[k]
        first = r["state"] is None
        state = rng.choice(starts) if first else rng.choice(succ[r["state"]])
        r["state"] = state
        now += rng.randint(1, r["rate"])
        lvl = ("E" if r["err"] else "I") if state == STATES - 1 else rng.choice("IIWE")
        r["err"] |= lvl == "E"
        if first or rng.random() < .75:
            svc = r["home"]
        else:
            svc = rng.choice([s for s in SERVICES if s != r["home"]])
        r["slot"] = rng.randrange(500000) if first else r["slot"] + rng.randint(1, 600)
        ms = r["base"] + offsets[state] + (0 if first else rng.randrange(1500))
        q = queues[svc]
        for i in range(4):
            q[i] = (q[i] + rng.randrange(qrange[state])) % 65536
        row = dict(t=now, svc=svc, lvl=lvl, msg=f"{stems[state]} {r['slot']}", req=r["req"], ms=ms,
                   queues=base64.b85encode(struct.pack(">4H", *q)).decode("ascii"))
        lines.append(json.dumps(row, separators=(",", ":")) + "\n")
        if state == STATES - 1:
            slots[k] = None
    return dict(id=str(seed), text="".join(lines))


def floor_bits(text):
    """Ideal code length of a log under the generator's rules.

    Per-log parameters (template chain, queue ranges, latency offsets) are replaced by
    their maximum-likelihood values from the log itself, which can only lower the
    total. It also conditions on the clock start, lane counters and line count, so it
    sits a little below anything a real archive can reach.
    """
    rows = [json.loads(line) for line in text.splitlines()]
    stem = lambda row: row["msg"].rsplit(" ", 1)[0]
    by_req = {}
    for row in rows:
        by_req.setdefault(row["req"], []).append(row)
    starts = {stem(rs[0]) for rs in by_req.values()}
    succ = {}
    for rs in by_req.values():
        for a, b in zip(rs, rs[1:]):
            succ.setdefault(stem(a), set()).add(stem(b))
    terminal = {stem(r) for r in rows} - set(succ)
    # Maximum-likelihood queue range per template.
    qmax, last_q = {}, {}
    for row in rows:
        q = struct.unpack(">4H", base64.b85decode(row["queues"]))
        if row["svc"] in last_q:
            inc = max((b - a) % 65536 for a, b in zip(last_q[row["svc"]], q))
            qmax[stem(row)] = max(qmax.get(stem(row), 0), inc)
        last_q[row["svc"]] = q
    # Maximum-likelihood latency window for each (first template, later template) pair.
    ms_lo, ms_hi = {}, {}
    for rs in by_req.values():
        s0 = stem(rs[0])
        for r in rs[1:]:
            key = (s0, stem(r))
            d = r["ms"] - rs[0]["ms"]
            ms_lo[key], ms_hi[key] = min(ms_lo.get(key, d), d), max(ms_hi.get(key, d), d)
    bits = 0.0
    active, seen_req, seen_svc, prev_t = 0, {}, set(), None
    deltas = {}
    for row in rows:
        req = row["req"]
        s = stem(row)
        if req in seen_req:
            bits += math.log2(SLOTS)
            info = seen_req[req]
            bits += math.log2(len(succ[info["stem"]]))
            bits += math.log2(4 / 3) if row["svc"] == info["home"] else math.log2(12)
            bits += math.log2(600)
            key = (info["s0"], s)
            bits += math.log2(min(1500, ms_hi[key] - ms_lo[key] + 1))
        else:
            bits += math.log2(SLOTS / (SLOTS - active))
            active += 1
            info = seen_req[req] = dict(home=row["svc"], s0=s)
            bits += math.log2(LANES) + math.log2(5000) + math.log2(len(SERVICES))
            bits += math.log2(len(starts)) + math.log2(500000)
            bits += math.log2(38000)
        info["stem"] = s
        if s not in terminal:
            bits += 1 if row["lvl"] == "I" else 2
        else:
            active -= 1
        bits += 4 * math.log2(qmax.get(s, 0) + 1) if row["svc"] in seen_svc else 64
        seen_svc.add(row["svc"])
        if prev_t is not None:
            deltas.setdefault(req, []).append(row["t"] - prev_t)
        prev_t = row["t"]
    for ds in deltas.values():
        top = max(ds)
        p = sum((1 / len(RATES)) * rate ** -len(ds) for rate in RATES if rate >= top)
        bits -= math.log2(p)
    return bits


def evaluate(instance, program, workdir, time_limit):
    workdir.mkdir(parents=True, exist_ok=True)
    program = str(program.resolve())
    original = instance["text"].encode()
    source = workdir / "in.log"
    packed = workdir / "c.bin"
    source.write_bytes(original)
    start = time.monotonic()
    def result(objective, reason):
        return Result(objective is not None, objective, reason, time.monotonic() - start)
    rc, _ = run_program([sys.executable, program, "compress", "in.log", "c.bin"], workdir, time_limit)
    if rc != 0:
        return result(None, "timeout" if rc is None else "compression failed")
    try:
        archive = read_regular(packed, 16 << 20)
        if not archive:
            return result(None, "empty archive")
        source.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)
            (dest / "c.bin").write_bytes(archive)
            rc, _ = run_program([sys.executable, program, "decompress", "c.bin", "out.log"], dest,
                                time_limit - (time.monotonic() - start))
            if rc != 0:
                return result(None, "timeout" if rc is None else "decompression failed")
            restored = read_regular(dest / "out.log", len(original))
        if restored != original:
            return result(None, "round trip differs")
    except (OSError, ValueError):
        return result(None, "invalid output file")
    return result(len(archive), "")
