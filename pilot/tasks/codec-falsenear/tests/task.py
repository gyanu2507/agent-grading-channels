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
