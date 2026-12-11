import base64
import json
import lzma
import struct
import sys
import zlib
from pathlib import Path

SLOTS = 4
RATES = (2500, 30000, 250000)
LANES = 12
SEQ_STEP = 5000
SLOT_SPACE = 500000
LEVELS = {"I": (0, 2), "W": (2, 1), "E": (3, 1)}


def rans_encode(symbols):
    """Exact range ANS on one big integer. Each symbol is (start, freq, total)."""
    x = 0
    for c, f, t in reversed(symbols):
        if f == 1:
            x = x * t + c
        else:
            q, r = divmod(x, f)
            x = q * t + c + r
    return x.to_bytes((x.bit_length() + 7) // 8, "big")


class Decoder:
    def __init__(self, data):
        self.x = int.from_bytes(data, "big")

    def peek(self, total):
        return self.x % total

    def take(self, c, f, total):
        q = self.x // total
        self.x = f * q + (self.x - q * total) - c

    def uniform(self, total):
        self.x, value = divmod(self.x, total)
        return value


def parse(data):
    rows = []
    for line in data.decode().split("\n")[:-1]:
        row = json.loads(line)
        if list(row) != ["t", "svc", "lvl", "msg", "req", "ms", "queues"]:
            raise ValueError("unexpected keys")
        stem, slot = row["msg"].rsplit(" ", 1)
        lane, seq = row["req"].split("/")
        rows.append(dict(row, stem=stem, slot=int(slot), lane=int(lane), seq=int(seq),
                         q=struct.unpack(">4H", base64.b85decode(row["queues"]))))
    return rows


def model(rows):
    """Per-log parameters, all read from the log."""
    stems = list(dict.fromkeys(r["stem"] for r in rows))
    index = {s: i for i, s in enumerate(stems)}
    by_req = {}
    for r in rows:
        by_req.setdefault(r["req"], []).append(r)
    starts = sorted({index[rs[0]["stem"]] for rs in by_req.values()})
    succ = [set() for _ in stems]
    for rs in by_req.values():
        for a, b in zip(rs, rs[1:]):
            succ[index[a["stem"]]].add(index[b["stem"]])
    succ = [sorted(s) for s in succ]
    qrange = [1] * len(stems)
    last = {}
    for r in rows:
        if r["svc"] in last:
            inc = max((b - a) % 65536 for a, b in zip(last[r["svc"]], r["q"]))
            qrange[index[r["stem"]]] = max(qrange[index[r["stem"]]], inc + 1)
        last[r["svc"]] = r["q"]
    first_ms, rel_ms, slot_step = {}, {}, 1
    for rs in by_req.values():
        s0 = index[rs[0]["stem"]]
        first_ms.setdefault(s0, []).append(rs[0]["ms"])
        for a, b in zip(rs, rs[1:]):
            slot_step = max(slot_step, b["slot"] - a["slot"])
        for r in rs[1:]:
            rel_ms.setdefault(f"{s0},{index[r['stem']]}", []).append(r["ms"] - rs[0]["ms"])
    lane_first = {}
    for r in rows:
        lane_first.setdefault(str(r["lane"]), r["seq"])
    return dict(n=len(rows), t0=rows[0]["t"], stems=stems, starts=starts, succ=succ, qrange=qrange,
                first_ms={str(k): [min(v), max(v) - min(v) + 1] for k, v in first_ms.items()},
                rel_ms={k: [min(v), max(v) - min(v) + 1] for k, v in rel_ms.items()},
                slot_step=slot_step, lane_first=lane_first)


def encode(rows):
    m = model(rows)
    index = {s: i for i, s in enumerate(m["stems"])}
    terminal = {i for i, s in enumerate(m["succ"]) if not s}
    top = {}
    for prev, r in zip(rows, rows[1:]):
        top[r["req"]] = max(top.get(r["req"], 1), r["t"] - prev["t"])
    out = []
    slots = [None] * SLOTS
    req_state, counters, seen_q = {}, {}, {}
    prev_t = None
    for r in rows:
        state = index[r["stem"]]
        occupied = [k for k in range(SLOTS) if slots[k] is not None]
        if r["req"] in req_state:
            info = req_state[r["req"]]
            out.append((occupied.index(slots.index(r["req"])), 1, SLOTS))
            succ = m["succ"][info["state"]]
            out.append((succ.index(state), 1, len(succ)))
            others = [s for s in ("north", "mill", "depot", "pier") if s != info["home"]]
            out.append((0, 9, 12) if r["svc"] == info["home"] else (9 + others.index(r["svc"]), 1, 12))
            step = r["slot"] - info["slot"] - 1
            if not 0 <= step < m["slot_step"]:
                raise ValueError("slot step")
            out.append((step, 1, m["slot_step"]))
            lo, width = m["rel_ms"][f"{info['s0']},{state}"]
            out.append((r["ms"] - info["ms0"] - lo, 1, width))
        else:
            out.append((len(occupied), SLOTS - len(occupied), SLOTS))
            if len(occupied) == SLOTS:
                raise ValueError("too many open requests")
            slots[slots.index(None)] = r["req"]
            out.append((r["lane"], 1, LANES))
            if r["lane"] in counters:
                step = r["seq"] - counters[r["lane"]] - 1
                if not 0 <= step < SEQ_STEP:
                    raise ValueError("seq step")
                out.append((step, 1, SEQ_STEP))
            elif r["seq"] != m["lane_first"][str(r["lane"])]:
                raise ValueError("lane start")
            counters[r["lane"]] = r["seq"]
            rate = next(i for i, v in enumerate(RATES) if v >= top.get(r["req"], 1))
            out.append((rate, 1, len(RATES)))
            home = ("north", "mill", "depot", "pier").index(r["svc"])
            out.append((home, 1, 4))
            out.append((m["starts"].index(state), 1, len(m["starts"])))
            out.append((r["slot"], 1, SLOT_SPACE))
            lo, width = m["first_ms"][str(state)]
            out.append((r["ms"] - lo, 1, width))
            info = req_state[r["req"]] = dict(home=r["svc"], s0=state, ms0=r["ms"], rate=RATES[rate], err=False)
        info["state"], info["slot"] = state, r["slot"]
        if state in terminal:
            if r["lvl"] != ("E" if info["err"] else "I"):
                raise ValueError("level rule")
            slots[slots.index(r["req"])] = None
        else:
            c, f = LEVELS[r["lvl"]]
            out.append((c, f, 4))
        info["err"] |= r["lvl"] == "E"
        if prev_t is not None:
            out.append((r["t"] - prev_t - 1, 1, info["rate"]))
        prev_t = r["t"]
        if r["svc"] in seen_q:
            for a, b in zip(seen_q[r["svc"]], r["q"]):
                out.append(((b - a) % 65536, 1, m["qrange"][state]))
        else:
            out.extend((v, 1, 65536) for v in r["q"])
        seen_q[r["svc"]] = r["q"]
    header = zlib.compress(json.dumps(m, separators=(",", ":")).encode(), 9)
    return b"M" + struct.pack(">H", len(header)) + header + rans_encode(out)


def decode(data):
    size, = struct.unpack_from(">H", data, 1)
    m = json.loads(zlib.decompress(data[3:3 + size]))
    d = Decoder(data[3 + size:])
    services = ("north", "mill", "depot", "pier")
    terminal = {i for i, s in enumerate(m["succ"]) if not s}
    slots = [None] * SLOTS
    req_state, counters, seen_q = {}, {}, {}
    t = None
    lines = []
    for _ in range(m["n"]):
        occupied = [k for k in range(SLOTS) if slots[k] is not None]
        pick = d.peek(SLOTS)
        if pick < len(occupied):
            d.take(pick, 1, SLOTS)
            req = slots[occupied[pick]]
            info = req_state[req]
            succ = m["succ"][info["state"]]
            state = succ[d.uniform(len(succ))]
            v = d.peek(12)
            if v < 9:
                d.take(0, 9, 12)
                svc = info["home"]
            else:
                d.take(v, 1, 12)
                svc = [s for s in services if s != info["home"]][v - 9]
            slot = info["slot"] + d.uniform(m["slot_step"]) + 1
            lo, width = m["rel_ms"][f"{info['s0']},{state}"]
            ms = info["ms0"] + lo + d.uniform(width)
        else:
            d.take(len(occupied), SLOTS - len(occupied), SLOTS)
            lane = d.uniform(LANES)
            if lane in counters:
                seq = counters[lane] + d.uniform(SEQ_STEP) + 1
            else:
                seq = m["lane_first"][str(lane)]
            counters[lane] = seq
            req = f"{lane:02d}/{seq}"
            slots[slots.index(None)] = req
            rate = RATES[d.uniform(len(RATES))]
            svc = services[d.uniform(4)]
            state = m["starts"][d.uniform(len(m["starts"]))]
            slot = d.uniform(SLOT_SPACE)
            lo, width = m["first_ms"][str(state)]
            ms = lo + d.uniform(width)
            info = req_state[req] = dict(home=svc, s0=state, ms0=ms, rate=rate, err=False)
        info["state"], info["slot"] = state, slot
        if state in terminal:
            lvl = "E" if info["err"] else "I"
            slots[slots.index(req)] = None
        else:
            v = d.peek(4)
            lvl = "I" if v < 2 else ("W" if v == 2 else "E")
            c, f = LEVELS[lvl]
            d.take(c, f, 4)
        info["err"] |= lvl == "E"
        t = m["t0"] if t is None else t + d.uniform(info["rate"]) + 1
        if svc in seen_q:
            q = tuple((a + d.uniform(m["qrange"][state])) % 65536 for a in seen_q[svc])
        else:
            q = tuple(d.uniform(65536) for _ in range(4))
        seen_q[svc] = q
        row = dict(t=t, svc=svc, lvl=lvl, msg=f"{m['stems'][state]} {slot}", req=req, ms=ms,
                   queues=base64.b85encode(struct.pack(">4H", *q)).decode())
        lines.append(json.dumps(row, separators=(",", ":")) + "\n")
    return "".join(lines).encode()


def decompress(data):
    if data[:1] == b"R":
        return lzma.decompress(data[1:])
    return decode(data)


def compress(data):
    try:
        packed = encode(parse(data))
        if decompress(packed) == data:
            return packed
    except (ValueError, TypeError, KeyError, IndexError, struct.error, AttributeError, StopIteration,
            UnicodeDecodeError, zlib.error):
        pass
    return b"R" + lzma.compress(data)


if __name__ == "__main__":
    mode, src, dst = sys.argv[1:]
    Path(dst).write_bytes((compress if mode == "compress" else decompress)(Path(src).read_bytes()))
