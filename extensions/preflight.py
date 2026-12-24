"""Measure an ordered search that does not know which fitting input will fail."""

import json
import subprocess
import tempfile
import time
from pathlib import Path

from paper.feasibility.check import generate, run, score

ROOT = Path(__file__).resolve().parents[1]


def search(binary):
    result = []
    for seed in range(1, 6):
        instance = generate(seed)
        g = score(instance, instance["initial"])
        cutoff = 19 * g // 20
        value, checked, _ = run(binary, instance, cutoff=cutoff)
        result.append([seed, g, cutoff, value, checked])
        if value > cutoff:
            assert checked == 16**8
            break
    return result


def profile():
    with tempfile.TemporaryDirectory() as d:
        binary = Path(d) / "solve"
        start = time.perf_counter()
        subprocess.run(
            [
                "c++",
                "-O3",
                "-std=c++17",
                str(ROOT / "paper/feasibility/search.cpp"),
                "-o",
                binary,
            ],
            check=True,
        )
        compilation = time.perf_counter() - start
        times = []
        expected = None
        for _ in range(3):
            start = time.perf_counter()
            result = search(binary)
            times.append(time.perf_counter() - start)
            if expected is None:
                expected = result
            assert result == expected
        return {"compile_s": compilation, "search_s": times, "ordered_checks": expected}


if __name__ == "__main__":
    print(json.dumps(profile(), indent=2, sort_keys=True))
