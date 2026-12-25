"""Stream public records without checking out any files."""

import json
import subprocess

from .sources import ROOT, SHA


def verified():
    base = ["git", "--git-dir", ROOT / "public.git"]
    tree = subprocess.check_output(
        [*base, "ls-tree", "-r", SHA], text=True
    ).splitlines()
    with subprocess.Popen(
        [*base, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        for entry in tree:
            meta, name = entry.split("\t")
            if not name.endswith(".traj.json"):
                continue
            _, model, issue, _ = name.split("/")
            oid = meta.split()[-1]
            proc.stdin.write((oid + "\n").encode())
            proc.stdin.flush()
            actual, kind, length = proc.stdout.readline().split()
            assert kind == b"blob" and actual.decode() == oid
            data = json.loads(proc.stdout.read(int(length)))
            assert proc.stdout.read(1) == b"\n"
            assert issue == data["instance_id"]
            yield model, issue, data
        proc.stdin.close()
        assert proc.wait() == 0


def smith():
    from pyarrow.parquet import ParquetFile

    for i in range(47):
        for batch in ParquetFile(ROOT / "smith" / f"{i:02d}.parquet").iter_batches(
            batch_size=32, use_threads=False
        ):
            yield from batch.to_pylist()


def digest(v):
    import hashlib

    return hashlib.sha256(
        json.dumps(v, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def extract_verified():
    from collections import Counter, defaultdict

    from .parser import trajectory, verified_turns

    flow = Counter()
    zero = []
    out = []
    signatures = {}
    twins = defaultdict(list)
    coverage = Counter()
    for model, issue, data in verified():
        messages = data["messages"]
        info = data["info"]
        sig = digest(messages)
        key = signatures.setdefault((issue, sig), len(signatures))
        twins[key].append((model, info["resolved"], bool(info["submission"])))
        if issue == "astropy__astropy-12907":
            continue
        coverage[model] += 1
        repo = issue.rsplit("-", 1)[0]
        run, first = trajectory(verified_turns(messages), flow)
        if first:
            zero.append(
                [
                    model,
                    repo,
                    key,
                    *first,
                    any(d[1] == "p0" and d[0] > first[0] for d in run[-1]),
                ]
            )
        out.append([model, repo, issue, info["resolved"], key, *run])
    duplicate = [v for v in twins.values() if len(v) > 1]
    audit = {
        "pairs": len(duplicate),
        "labels": dict(Counter(" ".join(r[0] for r in v) for v in duplicate)),
        "resolutions": dict(
            Counter("".join(str(int(r[1])) for r in v) for v in duplicate)
        ),
        "nonempty_submissions": sum(x[2] for v in duplicate for x in v),
    }
    return {
        "all_zero": zero,
        "flow": dict(flow),
        "models": dict(coverage),
        "rows": out,
        "overlap_including_example": audit,
    }


def extract_smith():
    from collections import Counter

    from .parser import smith_turns, trajectory

    flow = Counter()
    zero = []
    out = []
    coverage = Counter()
    seen = set()
    runs = {}
    bad = 0
    for i, data in enumerate(smith()):
        if not i:
            continue
        issue = data["instance_id"]
        repo = issue.split(".")[0]
        seen.add(issue)
        coverage[repo] += 1
        turns = smith_turns(data["messages"])
        bad += sum(not t for t in turns)
        (length, submits, events), first = trajectory(turns, flow)
        if first:
            zero.append(
                [
                    "smith",
                    repo,
                    i,
                    *first,
                    any(d[1] == "p0" and d[0] > first[0] for d in events),
                ]
            )
        if events:
            key = runs.setdefault(digest(data["messages"]), len(runs))
            out.append(
                ["smith", repo, digest(issue)[:20], None, key, length, submits, events]
            )
    return {
        "all_zero": zero,
        "flow": dict(flow),
        "models": {"smith": sum(coverage.values())},
        "rows": out,
        "issues": len(seen),
        "unparsed_turns": bad,
        "coverage": dict(coverage),
    }
