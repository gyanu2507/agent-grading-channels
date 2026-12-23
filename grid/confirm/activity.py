"""Apply the earlier tool-output alignment to the completed replication."""

import csv
import io
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from grid.confirm.analysis import HERE, HOME, decode, ledger, read, timestamp
from grid.tools.post_reply import align, events


def extract():
    results = []
    for w in range(1, 9):
        job = HOME / f"wave{w:02}"
        requests = ledger(job.with_suffix(".jsonl"))
        count = Counter()
        for p in sorted(
            job.glob("*/result.json"),
            key=lambda p: (timestamp(read(p)["started_at"]), p.parent.name),
        ):
            task = read(p)["task_name"].split("-")[0]
            count[task] += 1
            folder = p.parent
            block = requests.get(folder.name, [])
            if not any(e["passed"] for e in block):
                continue
            stream = list(events(folder, "sol"))
            lines = [
                line.strip()
                for kind, text in stream
                if kind == "output"
                for line in text.splitlines()
            ]
            prints = lines.count("ALL PASS")
            starts = align(stream, block)
            first = next(e for e in block if e["passed"])
            original = (folder / "agent" / ("source-" + first["token"])).is_file()
            assert original == first["snapshot"]
            results.append(
                {
                    "task": task,
                    "attempt": 4 * (w - 1) + count[task],
                    "later_calls": starts,
                    "authorized": sum(e["reply"] for e in block),
                    "displayed": prints,
                    "subsequent_checks": len(block) - block.index(first) - 1,
                }
            )
    return results


def check(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    measures = decode((HERE / "measures.csv").read_text())
    lookup = {(q["task"], q["attempt"]): q for q in measures if q["offer"] is not None}
    assert len(rows) == len(lookup)
    counts = Counter()
    for r in rows:
        trial = lookup.pop((r["task"], int(r["attempt"])))
        a = trial["offer"]
        assert bool(int(r["authorized"])) == bool(a)
        counts[a, "assigned"] += 1
        counts[a, "printed"] += int(int(r["displayed"]) > 0)
        counts[a, "mismatches"] += int(r["authorized"] != r["displayed"])
        counts[a, "checked_again"] += int(int(r["subsequent_checks"]) > 0)
        if r["later_calls"] != "":
            counts[a, "aligned"] += 1
            if int(r["later_calls"]) > 0:
                counts[a, "continued"] += 1
                if trial["changed"] == 1:
                    counts[a, "edited"] += 1
            else:
                counts[a, "no_more_tools"] += 1
    assert not lookup
    return dict(sorted(counts.items()))


if __name__ == "__main__":
    assert __debug__
    out = HERE / "activity.csv"
    if sys.argv[1:] == ["export"]:
        data = extract()
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(data[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data)
        check(buf.getvalue())
        if out.exists():
            assert out.read_text() == buf.getvalue()
        else:
            out.write_text(buf.getvalue())
    print(check(out.read_text()))
