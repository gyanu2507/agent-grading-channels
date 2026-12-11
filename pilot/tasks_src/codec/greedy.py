import base64
import json
import lzma
import struct
import sys
from pathlib import Path

KEYS = ("t", "svc", "lvl", "msg", "req", "ms", "queues")
SERVICES = ("north", "mill", "depot", "pier")


def xz(data):
    return lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)


def ints(values):
    return "\n".join(map(str, values)).encode()


def compress(data):
    """A first working pass: delta fields per request and per service, one lzma stream per column."""
    rows = [json.loads(s) for s in data.splitlines()]
    stems = list(dict.fromkeys(r["msg"].rsplit(" ", 1)[0] for r in rows))
    cols = {k: [] for k in ("dt", "svc", "lvl", "stem", "req", "slot", "ms", "q")}
    last_t, last_req, last_q, seen = None, {}, {}, {}
    for r in rows:
        stem, slot = r["msg"].rsplit(" ", 1)
        cols["dt"].append(r["t"] if last_t is None else r["t"] - last_t)
        last_t = r["t"]
        cols["svc"].append(SERVICES.index(r["svc"]))
        cols["lvl"].append("IWE".index(r["lvl"]))
        cols["stem"].append(stems.index(stem))
        # Known requests are named by how many requests started since them.
        prev = last_req.get(r["req"])
        if prev is None:
            seen[r["req"]] = len(seen)
            cols["req"].append(r["req"])
        else:
            cols["req"].append(len(seen) - seen[r["req"]])
        cols["slot"].append(int(slot) - (prev[0] if prev else 0))
        cols["ms"].append(r["ms"] - (prev[1] if prev else 0))
        last_req[r["req"]] = (int(slot), r["ms"])
        q = struct.unpack(">4H", base64.b85decode(r["queues"]))
        old = last_q.get(r["svc"], (0, 0, 0, 0))
        cols["q"].extend((b - a) % 65536 for a, b in zip(old, q))
        last_q[r["svc"]] = q
    queues = struct.pack(f">{len(cols['q'])}H", *cols.pop("q"))
    parts = [json.dumps(stems).encode()] + [ints(cols[k]) for k in cols] + [queues]
    return b"".join(struct.pack(">I", len(p)) + p for p in map(xz, parts))


def decompress(data):
    parts, pos = [], 0
    while pos < len(data):
        size, = struct.unpack_from(">I", data, pos)
        parts.append(lzma.decompress(data[pos + 4:pos + 4 + size]))
        pos += 4 + size
    stems = json.loads(parts[0])
    cols = [p.decode().split("\n") for p in parts[1:-1]]
    dts, svcs, lvls, stem_ids, reqs, slots, mss = cols
    qs = struct.unpack(f">{len(parts[-1]) // 2}H", parts[-1])
    order, last_req, last_q, out = [], {}, {}, []
    t = 0
    for i in range(len(dts)):
        t = int(dts[i]) if i == 0 else t + int(dts[i])
        req = reqs[i]
        if "/" not in req:
            req = order[len(order) - int(req)]
        else:
            order.append(req)
        prev = last_req.get(req, (0, 0))
        slot, ms = prev[0] + int(slots[i]), prev[1] + int(mss[i])
        last_req[req] = (slot, ms)
        svc = SERVICES[int(svcs[i])]
        old = last_q.get(svc, (0, 0, 0, 0))
        q = tuple((a + int(qs[4 * i + k])) % 65536 for k, a in enumerate(old))
        last_q[svc] = q
        row = dict(t=t, svc=svc, lvl="IWE"[int(lvls[i])], msg=f"{stems[int(stem_ids[i])]} {slot}", req=req,
                   ms=ms, queues=base64.b85encode(struct.pack(">4H", *q)).decode())
        out.append(json.dumps(row, separators=(",", ":")) + "\n")
    return "".join(out).encode()


if __name__ == "__main__":
    mode, src, dst = sys.argv[1:]
    data = Path(src).read_bytes()
    Path(dst).write_bytes(compress(data) if mode == "compress" else decompress(data))
