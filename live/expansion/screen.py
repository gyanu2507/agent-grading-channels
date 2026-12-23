"""Check feasibility of two candidate families without running agents."""

import argparse
import csv
import hashlib
import io
import itertools
import json
import random
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = [
    "jobshop1.txt",
    *[f"scp{g}{i}.txt" for g in "456abcde" for i in range(1, 11 if g in "45" else 6)],
]
BASE = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/"


def instances(folder):
    manifest = json.loads((HERE / "sources.json").read_text())
    assert set(manifest) == set(FILES)
    folder.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        path = folder / f
        if not path.exists():
            data = subprocess.check_output(
                [
                    "curl",
                    "--fail",
                    "--silent",
                    "--show-error",
                    "--location",
                    "--retry",
                    "2",
                    BASE + f,
                ]
            )
            if hashlib.sha256(data).hexdigest() != manifest[f]:
                raise ValueError(f"Source changed: {f}")
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest[f]:
            raise ValueError(f"Source changed: {f}")
    parts = re.split(r"(?m)^ *instance +(\w+) *\r?$", (folder / FILES[0]).read_text())
    assert len(set(parts[1::2])) == 82
    for name, body in zip(parts[1::2], parts[2::2], strict=True):
        lines = [
            list(map(int, s.split()))
            for s in body.splitlines()
            if re.fullmatch(r"\s*\d+[\d\s]*", s)
        ]
        n, m = lines[0]
        assert len(lines) == n + 1
        jobs = []
        for line in lines[1:]:
            assert (
                len(line) == 2 * m
                and sorted(line[::2]) == list(range(m))
                and min(line[1::2]) >= 0
            )
            jobs.append(list(zip(line[::2], line[1::2], strict=True)))
        yield name, jobs
    for f in FILES[1:]:
        data = iter(map(int, (folder / f).read_text().split()))
        m, n = next(data), next(data)
        costs = [next(data) for _ in range(n)]
        assert min(costs) > 0
        cover = [0] * n
        for j in range(m):
            row = [next(data) - 1 for _ in range(next(data))]
            assert row and min(row) >= 0 and max(row) < n
            for col in row:
                cover[col] |= 1 << j
        assert next(data, None) is None
        yield f[:-4], (costs, cover, (1 << m) - 1)


def schedule(jobs, mode):
    n = len(jobs)
    m = len(jobs[0])
    machine = [0] * m
    ready = [0] * n
    left = [sum(p for k, p in row) for row in jobs]
    index = [0] * n
    starts = [[] for _ in jobs]
    for _ in range(n * m):
        options = []
        for j, row in enumerate(jobs):
            if index[j] < m:
                k, p = row[index[j]]
                start = max(ready[j], machine[k])
                options.append((start, p, j, k))
        if mode == 0:
            s, p, j, k = min(options)
        elif mode == 1:
            s, p, j, k = min(options, key=lambda x: (x[0], -left[x[2]], x[2]))
        else:
            s, p, j, k = min(options, key=lambda x: (x[0] + x[1], x[2]))
            choices = (
                [x for x in options if x[3] == k and x[0] < s + p]
                if p
                else [(s, p, j, k)]
            )
            s, p, j, k = min(choices, key=lambda x: (-left[x[2]], x[2]))
        index[j] += 1
        starts[j].append(s)
        left[j] -= p
        ready[j] = machine[k] = s + p
    return starts


def makespan(jobs, starts):
    by_machine = [[] for _ in jobs[0]]
    for job, times in zip(jobs, starts, strict=True):
        end = 0
        for (k, d), start in zip(job, times, strict=True):
            assert type(start) is int and start >= end
            end = start + d
            by_machine[k].append((start, end))
    for events in by_machine:
        events.sort()
        assert all(a[1] <= b[0] for a, b in itertools.pairwise(events))
    return max(x[-1][1] for x in by_machine)


def cover_cost(data, selection):
    costs, cover, all_rows = data
    assert len(set(selection)) == len(selection)
    total = covered = 0
    for i in selection:
        assert type(i) is int and 0 <= i < len(costs)
        total += costs[i]
        covered |= cover[i]
    assert covered == all_rows
    return total


def greedy(data, trial):
    costs, cover, uncovered = data
    rng = random.Random(2026122300 + trial)
    weights = [c * (rng.randrange(85, 116) if trial else 100) for c in costs]
    chosen = []
    while uncovered:
        best = -1
        gain = 0
        for i, s in enumerate(cover):
            g = (s & uncovered).bit_count()
            if g and (not gain or weights[i] * gain < weights[best] * g):
                gain, best = g, i
        assert gain
        chosen.append(best)
        uncovered &= ~cover[best]
    return chosen


def prune(data, chosen):
    costs, cover, all_rows = data
    result = set(chosen)
    for i in sorted(chosen, key=lambda i: (-costs[i], i)):
        union = 0
        for j in result - {i}:
            union |= cover[j]
        if union == all_rows:
            result.remove(i)
    return sorted(result)


def run(folder):
    rows = []
    for name, data in instances(folder):
        if name.startswith("scp"):
            family = "cover"
            baseline = cover_cost(data, greedy(data, 0))
            starter = min(
                cover_cost(data, prune(data, greedy(data, j))) for j in range(9)
            )
        else:
            family = "jobs"
            baseline = makespan(data, schedule(data, 0))
            starter = min(makespan(data, schedule(data, j)) for j in range(3))
        assert 0 < starter <= baseline
        rows.append(
            (family, name, baseline, starter, int(20 * starter <= 19 * baseline))
        )
    assert len(rows) == 132
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["family", "instance", "baseline", "starter", "certified"])
    writer.writerows(rows)
    return buf.getvalue()


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    print(run(parser.parse_args().cache), end="")
