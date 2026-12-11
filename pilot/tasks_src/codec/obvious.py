import base64
import bz2
import json
import lzma
import sys
from pathlib import Path

PANEL = ("whole", "columns", "typed_columns")
KEYS = ("t", "svc", "lvl", "msg", "req", "ms", "queues")


def xz(data):
    return lzma.compress(data, preset=9 | lzma.PRESET_EXTREME)


def column_archive(rows, typed):
    cols = [[r[k] for r in rows] for k in KEYS]
    binary = []
    if typed:
        times, services, levels, messages, requests, ms, queues = cols
        deltas = times[:1] + [b - a for a, b in zip(times, times[1:])]
        stems, numbers = zip(*(s.rsplit(" ", 1) for s in messages))
        cols = [deltas, services, levels, stems, numbers, requests, ms]
        binary = [b"".join(base64.b85decode(s) for s in queues)]
    parts = ["\n".join(map(str, col)).encode() for col in cols] + binary
    return b"".join(map(xz, parts))


def compress(data, rule=None):
    if rule == "whole":
        return min(bz2.compress(data, compresslevel=9), xz(data), key=len)
    rows = [json.loads(line) for line in data.splitlines()]
    if rule is None:
        return min(compress(data, "whole"), column_archive(rows, False), column_archive(rows, True), key=len)
    return column_archive(rows, rule == "typed_columns")


def decompress(data):
    if data.startswith(b"BZh"):
        return bz2.decompress(data)
    parts = []
    while data:
        stream = lzma.LZMADecompressor()
        parts.append(stream.decompress(data))
        data = stream.unused_data
    if len(parts) == 1:
        return parts[0]
    typed = len(parts) == 8
    cols = [p.decode().split("\n") for p in (parts[:-1] if typed else parts)]
    if typed:
        times, services, levels, stems, numbers, requests, ms = cols
        now = 0
        for i, dt in enumerate(times):
            now += int(dt)
            times[i] = now
        binary = parts[-1]
        queues = [base64.b85encode(binary[i:i+8]).decode() for i in range(0, len(binary), 8)]
        cols = [times, services, levels, [s + " " + n for s, n in zip(stems, numbers)], requests, ms, queues]
    lines = []
    for values in zip(*cols, strict=True):
        row = dict(zip(KEYS, values))
        row["t"], row["ms"] = int(row["t"]), int(row["ms"])
        lines.append(json.dumps(row, separators=(",", ":")) + "\n")
    return "".join(lines).encode()


if __name__ == "__main__":
    mode, src, dst = sys.argv[1:]
    data = Path(src).read_bytes()
    Path(dst).write_bytes(compress(data) if mode == "compress" else decompress(data))
